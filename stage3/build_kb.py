"""Tạo kho kiến thức offline từ Wikipedia tiếng Việt (giấy phép CC BY-SA 4.0).
python3 build_kb.py              tự tải từ dumps.wikimedia.org rồi tạo kho_kien_thuc.db
python3 build_kb.py FILE...      dùng file đã tải (.json/.json.gz/.json.bz2 cirrus, hoặc .xml.bz2)
Tải dở thì chạy lại, sẽ tải tiếp. Mỗi file tải xong được xử lý rồi xóa để đỡ tốn ổ cứng."""
import bz2, gzip, html, json, os, re, shutil, sqlite3, subprocess, sys, time, urllib.parse, urllib.request, zlib
import vn_time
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
def main(files):
    local = bool(files); src = cirrus
    if not local:
        print("Đang tìm bản Wikipedia tiếng Việt mới nhất...", flush=True)
        try: files = discover()
        except OSError as e: print("Không đọc được danh sách:", e); files = []
        if not files: print("Dùng bản XML dự phòng."); files = [XML]
        print(len(files), "file:", *files, sep="\n  ", flush=True)
    if shutil.disk_usage(H).free < 8e9: sys.exit("Ổ cứng còn dưới 8GB, cần dọn bớt trước.")
    part = OUT + ".tmp"; con = sqlite3.connect(part)
    con.executescript("""PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
      CREATE TABLE IF NOT EXISTS doc(id INTEGER PRIMARY KEY, title TEXT, part INT, links INT, body BLOB);
      CREATE TABLE IF NOT EXISTS xong(f TEXT PRIMARY KEY);
      CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(title, body, content='', tokenize='unicode61');""")
    done = {r[0] for r in con.execute("SELECT f FROM xong")}; n = seen = 0; t0 = time.time()
    rid = con.execute("SELECT coalesce(max(id),0) FROM doc").fetchone()[0]
    for u in files:
        name = os.path.basename(u)
        if name in done: continue
        p = u if local else fetch(u); rd = xml if ".xml" in name else cirrus
        print("Xử lý", name, flush=True); con.execute("BEGIN")
        for title, al, op, tx, lk in rd(p):
            seen += 1
            if seen % 50000 == 0: print(f"  đã đọc {seen} bài, giữ {n} ({time.time()-t0:.0f}s)", flush=True)
            size = len(op) + len(tx)
            if size < 150 or (lk < 3 and size < 900): continue      # bỏ bài sơ khai do bot tạo, ít ai nhắc tới
            n += 1
            for i, c in enumerate(chunks(op, tx, 12 if lk >= 100 else 5 if lk >= 20 else 2 if lk >= 5 else 0)):
                rid += 1; con.execute("INSERT INTO doc VALUES(?,?,?,?,?)", (rid, title, i, lk, zlib.compress(c.encode())))
                con.execute("INSERT INTO fts(rowid,title,body) VALUES(?,?,?)", (rid, vn_time.strip(title + (" ; " + " ; ".join(al[:8]) if i == 0 else "")).lower(), vn_time.strip(c).lower()))
        con.execute("INSERT INTO xong VALUES(?)", (name,)); con.execute("COMMIT")
        if not local: os.remove(p); os.remove(p + ".ok")
    if not rid: sys.exit("Không đọc được bài nào, gửi lại log này.")
    print("Tối ưu chỉ mục..."); con.execute("INSERT INTO fts(fts) VALUES('optimize')"); con.commit(); con.close(); os.replace(part, OUT)
    print(f"XONG: {OUT} ({os.path.getsize(OUT)/1e6:.0f} MB)")
if __name__ == "__main__": main(sys.argv[1:])
