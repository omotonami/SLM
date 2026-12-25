"""Tạo kho kiến thức offline từ Wikipedia tiếng Việt (giấy phép CC BY-SA 4.0).
python3 build_kb.py              tự tải từ dumps.wikimedia.org rồi tạo kho_kien_thuc.db
python3 build_kb.py FILE...      dùng file đã tải (.json/.json.gz/.json.bz2 cirrus, hoặc .xml.bz2)
Tải dở thì chạy lại, sẽ tải tiếp. Mỗi file tải xong được xử lý rồi xóa để đỡ tốn ổ cứng."""
import bz2, gzip, html, json, os, re, sqlite3, subprocess, sys, time, urllib.parse, urllib.request, zlib
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get("SLM_KB", os.path.join(H, "kho_kien_thuc.db")); TMP = os.path.join(H, "tai_ve")
ROOT = "https://dumps.wikimedia.org/other/cirrus_search_index/"; XML = "https://dumps.wikimedia.org/viwiki/latest/viwiki-latest-pages-articles.xml.bz2"
UA = {"User-Agent": "SLM-Viet-offline-kb/1.0"}
def links(url):
    s = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")
    return [urllib.parse.urljoin(url, html.unescape(h)) for h in re.findall(r'href="([^"?#]+)"', s) if not h.startswith((".."))]
def discover():
    """Tìm bản mới nhất có viwiki_content, không giả định tên thư mục con."""
    days = sorted([u for u in links(ROOT) if re.search(r"/\d{8}/$", u)], reverse=True)
    for d in days[:6]:
        L = [u for u in links(d) if u.startswith(d)]
        c = [u for u in L if "viwiki_content" in urllib.parse.unquote(u)]
        files = [u for u in c if not u.endswith("/")]
        for u in c:
            if u.endswith("/"): files += [x for x in links(u) if x.startswith(u)]
        files = [f for f in files if re.search(r"\.json(\.gz|\.bz2)?$", f)]
        if files: return sorted(set(files))
    return []
def fetch(u):
    os.makedirs(TMP, exist_ok=True); p = os.path.join(TMP, urllib.parse.unquote(u.rsplit("/", 1)[1]))
    if os.path.exists(p + ".ok"): return p
    for _ in range(8):
        if subprocess.call(["curl", "-fL", "-C", "-", "--retry", "5", "-A", UA["User-Agent"], "-o", p, u]) in (0,): open(p + ".ok", "w").close(); return p
        time.sleep(5)
    sys.exit("Không tải được " + u + ". Chạy lại lệnh cũ để tải tiếp.")
def opener(p): return (bz2.open if p.endswith(".bz2") else gzip.open if p.endswith(".gz") else open)(p, "rt", encoding="utf-8", errors="replace")
def cirrus(p):
    with opener(p) as f:
        for l in f:
            try: d = json.loads(l)
            except ValueError: continue
            d = d.get("_source", d)
            if not d.get("title") or d.get("namespace", 0) != 0: continue
            al = [r.get("title", "") for r in d.get("redirect") or [] if isinstance(r, dict) and r.get("namespace", 0) == 0]
            yield d["title"], al, d.get("opening_text") or "", d.get("text") or "", d.get("incoming_links") or 0
def clean(w):
    w = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", w, flags=re.S)
    for _ in range(6): w = re.sub(r"\{\{[^{}]*\}\}|\{\|[^{}]*?\|\}", "", w, flags=re.S)
    w = re.sub(r"\[\[(?:Tập tin|Hình|File|Image|Thể loại|Category):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]", "", w)
    w = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", w); w = re.sub(r"\[https?://\S+ ?([^\]]*)\]", r"\1", w)
    return html.unescape(re.sub(r"<[^>]+>|'{2,}", "", w))
def xml(p):
    import xml.etree.ElementTree as E
    with (bz2.open(p) if p.endswith(".bz2") else open(p, "rb")) as f:
        for _, e in E.iterparse(f):
            if e.tag.rsplit("}", 1)[-1] != "page": continue
            g = {c.tag.rsplit("}", 1)[-1]: c for c in e.iter()}
            if g["ns"].text == "0" and "redirect" not in g and g["text"].text:
                t = clean(g["text"].text); a = re.split(r"\n==", t, maxsplit=1)
                yield g["title"].text, [], a[0].strip(), re.sub(r"=+", " ", a[1] if len(a) > 1 else ""), len(g["text"].text) // 400
            e.clear()
def chunks(op, tx, n):
    sp = lambda s: re.sub(r"\s+", " ", s).strip(); op, tx = sp(op), sp(tx)
    if tx.startswith(op): tx = tx[len(op):].strip()
    yield (op or tx)[:1300]
    if not op: tx = tx[1300:]
    parts, cur = 0, ""
    for s in re.split(r"(?<=[.!?]) ", tx):
        if parts >= n: return
        if len(cur) + len(s) > 950 and cur: yield cur; parts += 1; cur = ""
        cur = (cur + " " + s[:950]).strip()
    if len(cur) > 200 and parts < n: yield cur
def pack(ids, val):
    o = bytearray(); last = 0
    for d, v in zip(ids, val):
        n = d - last; last = d
        while n > 127: o.append(n & 127 | 128); n >>= 7
        o.append(n); o.append(v)
    return bytes(o)
def main(files):
    import numpy as np, kb
    from array import array
    TOP = int(os.environ.get("SLM_KB_TOP", 260000)); local = bool(files)
    if not local:
        print("Đang tìm bản Wikipedia tiếng Việt mới nhất...", flush=True)
        try: files = discover()
        except OSError as e: print("Không đọc được danh sách:", e); files = []
        if not files: print("Dùng bản XML dự phòng."); files = [XML]
        print(len(files), "file:", *files, sep="\n  ", flush=True)
    A, seen, t0 = [], 0, time.time()
    for u in files:
        p = u if local else fetch(u); print("Đọc", os.path.basename(p), flush=True)
        for title, al, op, tx, lk in (xml if ".xml" in p else cirrus)(p):
            seen += 1
            if seen % 100000 == 0: print(f"  đã đọc {seen}, giữ {len(A)} ({time.time()-t0:.0f}s)", flush=True)
            if len(op) + len(tx) < 200 or (lk < 3 and not local) or re.search(r"\(định hướng\)$", title): continue
            A.append((lk, title, al[:8], zlib.compress(json.dumps([op[:1400], tx[:11000]], ensure_ascii=False).encode(), 1)))
        if not local: os.remove(p); os.remove(p + ".ok")
    if not A: sys.exit("Không đọc được bài nào, gửi lại log này.")
    A.sort(key=lambda x: (-x[0], x[1])); print(f"{len(A)} bài đủ điều kiện, giữ {min(TOP, len(A))}. Bài cuối có {A[:TOP][-1][0]} liên kết tới", flush=True)
    part = OUT + ".tmp"
    if os.path.exists(part): os.remove(part)
    con = sqlite3.connect(part); con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA page_size=8192; CREATE TABLE doc(id INTEGER PRIMARY KEY, title TEXT, part INT, links INT, body BLOB); CREATE TABLE term(t TEXT PRIMARY KEY, df INT, p BLOB) WITHOUT ROWID; CREATE TABLE meta(k TEXT PRIMARY KEY, v);")
    V, T, I, F, L, rid = {}, array("I"), array("I"), array("f"), array("I"), 0
    for r, (lk, title, al, z) in enumerate(A[:TOP]):
        op, tx = json.loads(zlib.decompress(z)); wt = kb.tok(kb.plain(title)); wa = kb.tok(kb.plain(" ; ".join(al)))
        for i, c in enumerate(chunks(op, tx, 8 if r < 8000 else 4 if r < 25000 else 2 if r < 60000 else 0)):
            rid += 1; con.execute("INSERT INTO doc VALUES(?,?,?,?,?)", (rid, title, i, lk, zlib.compress(c.encode(), 9)))
            w = kb.tok(kb.plain(c)); g = {}
            for ws, x in ((wt, 5.), (wa if i == 0 else [], 2.), (w, 1.)):
                for q in ws: g[q] = g.get(q, 0) + x
                for a, b in zip(ws, ws[1:]):
                    if a in kb.STOP0 and b in kb.STOP0: continue
                    g[a + " " + b] = g.get(a + " " + b, 0) + x
            L.append(len(w) + 1)
            for q, x in g.items(): T.append(V.setdefault(q, len(V))); I.append(rid); F.append(x)
    n = rid; print(f"{n} đoạn, {len(V)} từ/cặp từ, {len(T)} mục ({time.time()-t0:.0f}s)", flush=True); del A
    T, I, F, L = (np.frombuffer(x, d) for x, d in ((T, np.uint32), (I, np.uint32), (F, np.float32), (L, np.uint32)))
    ln = L[I - 1] / L.mean(); S = np.clip(F * 2.2 / (F + 1.2 * (.4 + .6 * ln)) * 115, 1, 255).astype(np.uint8)
    o = np.lexsort((I, T)); T, I, S = T[o], I[o], S[o]; edge = np.r_[np.flatnonzero(np.r_[True, T[1:] != T[:-1]]), len(T)]; names = [None] * len(V)
    for q, i in V.items(): names[i] = q
    def rows():
        for a, b in zip(edge[:-1], edge[1:]):
            q, df = names[T[a]], int(b - a)
            if df < (4 if " " in q else 1) and not local: continue
            ii, ss = I[a:b], S[a:b]
            if df > 15000: m = np.sort(np.argsort(-ss.astype(int), kind="stable")[:15000]); ii, ss = ii[m], ss[m]
            yield q, df, pack(ii.tolist(), ss.tolist())
    con.executemany("INSERT INTO term VALUES(?,?,?)", rows()); con.execute("INSERT INTO meta VALUES('n',?)", (n,)); con.execute("INSERT INTO meta VALUES('nguon',?)", ("Wikipedia tiếng Việt, CC BY-SA 4.0, " + time.strftime("%Y-%m-%d"),))
    con.commit(); con.execute("VACUUM"); con.close(); os.replace(part, OUT); print(f"XONG: {OUT} ({os.path.getsize(OUT)/1e6:.0f} MB, {time.time()-t0:.0f}s)")
if __name__ == "__main__": main(sys.argv[1:])
