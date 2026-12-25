"""Kho kiến thức offline (SQLite, chỉ mục tự làm, chạy được cả trên Android) + trả lời dựa trên tài liệu. File kho: kho_kien_thuc.db (tạo bằng build_kb.py)."""
import math, os, re, sqlite3, unicodedata, zlib
import vn_time, slm_core
DB = os.environ.get("SLM_KB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "kho_kien_thuc.db"))
STOP = set("là gì ai nào đâu bao nhiêu mấy khi có không ở của và thì được cho biết hãy hỏi vậy nhỉ thế à ạ đã đang sẽ bị do bởi với các những một cái trong về từ ra vào nằm tên gọi như này đó kia hay hoặc ta tại vì sao mình tôi bạn em xin giúp giải thích ngắn gọn la gi ai nao dau bao nhieu may khi co khong o cua va thi duoc cho biet".split())
_T = {a + b: c + d for a, b, c, d in [x for v in ("oa", "oe", "uy") for x in zip(v[0] * 5, {"a": "àáảãạ", "e": "èéẻẽẹ", "y": "ỳýỷỹỵ"}[v[1]], {"o": "òóỏõọ", "u": "ùúủũụ"}[v[0]], v[1] * 5)]}
def norm(s):
    """Thống nhất kiểu đặt dấu: hoá -> hóa, thuỷ -> thủy (trừ 'quý')."""
    return re.sub(r"(?<!q)(?:" + "|".join(_T) + r")(?!\w)", lambda m: _T[m[0]], unicodedata.normalize("NFC", s).lower())
tok = lambda s: re.findall(r"\w+", norm(s))
plain = lambda s: vn_time.strip(s).lower()
def ready(): return os.path.exists(DB)
def connect(path=None): return sqlite3.connect(f"file:{path or DB}?mode=ro", uri=True, check_same_thread=False)

FACT = (r"là gì|là ai|ở đâu|nằm ở|năm nào|ngày nào|khi nào|bao nhiêu|mấy (?:tỉnh|nước|người|năm|tầng|hành tinh)|(?:^|\s)ai (?:là|đã|phát minh|sáng tác|viết|tìm ra|sáng lập|vẽ|đặt)"
        r"|(?:nước|quốc gia|sông|núi|thành phố|tỉnh|con|loài|đảo|hồ|biển|châu lục|hành tinh|đại dương|vua|triều đại|ngôn ngữ|nguyên tố|ngọn núi|sa mạc) nào|nào (?:lớn|cao|dài|sâu|nhỏ|đông|nhanh|nặng|nhiều|ở|thuộc|của|viết|đầu|cuối|nổi tiếng)|^ai |phát hiện ra|nào\s*\??$|virus nào|công ty nào|nào chạy|thứ mấy|thủ đô|tác giả|nghĩa là|do ai|của ai|thuộc (?:tỉnh|nước|châu)")
NOT = r"mình|tao|tui|tôi|bạn|em |anh ấy|dịch|viết (?:cho|giúp|một|hàm|bài|code)|gợi ý|kể (?:chuyện|một|mình)|tiếng (?:anh|nhật|hàn|trung|pháp)|thuế|lương|luật|thủ tục|khiếu nại|vay|lãi|bệnh|thuốc|đau|triệu chứng|hợp đồng|tính giúp|\d+\s*(?:cộng|trừ|nhân|chia|[-+*/x])\s*\d+"
def is_fact(text):
    return len(text) < 110 and bool(slm_core._rx(rf"(?:{FACT})", text).search(text)) and not slm_core._rx(rf"(?<!\w)(?:{NOT})", text).search(text)

def terms(q):
    """Từ khóa đã bỏ dấu + cặp từ liền nhau (cặp từ giúp phân biệt "thủ đô" với "thu", "đo")."""
    w = tok(plain(q)); kw = [x for x in w if x not in STOP0] or w
    return list(dict.fromkeys(kw + [f"{a} {b}" for a, b in zip(w, w[1:]) if not (a in STOP0 and b in STOP0)]))[:24]
STOP0 = {plain(x) for x in STOP}
def unpack(p):
    d = i = 0
    while i < len(p):
        n = s = 0
        while True:
            c = p[i]; i += 1; n |= (c & 127) << s; s += 7
            if c < 128: break
        d += n; yield d, p[i]; i += 1
def candidates(q, con, k=120, W=None):
    N = con.execute("SELECT v FROM meta WHERE k='n'").fetchone()[0]; sc = {}; W = {} if W is None else W
    for t in terms(q):
        r = con.execute("SELECT df, p FROM term WHERE t=?", (t,)).fetchone()
        if not r: continue
        idf = W[t] = math.log(1 + N / r[0])
        for d, v in unpack(r[1]): sc[d] = sc.get(d, 0) + idf * v
    return sorted(sc, key=lambda d: (-sc[d], d))[:k]
def snip(text, ks, f, n):
    """Cắt đoạn n ký tự chứa nhiều từ khóa nhất, theo ranh giới câu."""
    S = re.split(r"(?<=[.!?;]) ", text); best = (-1, 0, 0)
    if len(text) <= n: return text
    for i in range(len(S)):
        L, j = 0, i
        while j < len(S) and (L + len(S[j]) <= n or j == i): L += len(S[j]) + 1; j += 1
        ws = set(tok(f(" ".join(S[i:j])))); c = sum(w in ws for w in ks)
        if c > best[0]: best = (c, i, j)
    return " ".join(S[best[1]:best[2]])[:n]
def run(seq, flat):
    """Chuỗi từ liên tiếp dài nhất của câu hỏi xuất hiện nguyên văn trong đoạn ("cao nhất việt nam")."""
    best = 0
    for i in range(len(seq)):
        while i + best < len(seq) and " " + " ".join(seq[i:i + best + 1]) + " " in flat: best += 1
    return best
def rank(q, docs, W, k=3, n=700):
    q = norm(q); kw = [w for w in tok(q) if w not in STOP] or tok(q)
    nod = plain(q) == q; f = plain if nod else norm; ks = list(dict.fromkeys(kw)); out = []
    iw = {w: W.get(plain(w), 12.) for w in ks}; tot = sum(iw.values()); m = max(1, len(kw) - 1)
    for rid, title, part, links, body in docs:
        words = tok(f(title + " . " + body)); ws = set(words); flat = " " + " ".join(words) + " "
        tw = [w for w in tok(re.sub(r"\(.*?\)", "", f(title))) if w not in STOP]
        s = 3 * sum(iw[w] for w in ks if w in ws) / tot + 1.5 * max(0, run(kw, flat) - 1) / m + 1.0 * sum(" " + a + " " + b + " " in flat for a, b in zip(kw, kw[1:])) / m
        if tw: s += 1.2 * sum(w in iw for w in tw) / len(tw) * min(1, sum(iw[w] for w in set(tw) if w in iw) / tot + .3)
        out.append((s + .06 * math.log1p(links) + (.25 if part == 0 else 0), title, body, rid))
    out.sort(key=lambda x: (-round(x[0], 6), x[3])); res, seen = [], {}
    for s, t, b, _ in out:
        if seen.get(t, 0) >= 2: continue
        seen[t] = seen.get(t, 0) + 1; res.append({"score": round(s, 2), "title": t, "text": snip(b, ks, f, n)})
        if len(res) == k: break
    return res

def search(q, con, k=3, n=700):
    W = {}; ids = candidates(norm(q), con, 120, W)
    rows = [con.execute("SELECT id, title, part, links, body FROM doc WHERE id=?", (i,)).fetchone() for i in ids]
    return rank(q, [(*r[:4], zlib.decompress(r[4]).decode()) for r in rows], W, k, n)

SYS = "Bạn trả lời câu hỏi bằng tiếng Việt, CHỈ dựa vào tài liệu được đưa. Trả lời thẳng vào câu hỏi trong 1 đến 2 câu, chép đúng tên riêng và con số trong tài liệu. Nếu tài liệu không chứa câu trả lời, chỉ in: KHÔNG CÓ"
RAW = [None]
def answer(q, docs, slot=None):
    """-> (câu trả lời, [tên bài]) hoặc (None, []) nếu tài liệu không có đáp án."""
    docs = [d for d in docs if d["score"] >= 2.4]            # không khớp đủ thì đừng đưa cho model
    if not docs: return None, []
    ctx = "\n\n".join(f"[{i}] {d['title']}\n{d['text']}" for i, d in enumerate(docs, 1))
    o = slm_core.complete([{"role": "system", "content": SYS}, {"role": "user", "content": f"Tài liệu:\n{ctx}\n\nCâu hỏi: {q}"}], max_tokens=160, slot=slot)
    RAW[0] = o
    o = re.sub(r"\s*\[\d\]|\*\*", "", o).strip(); o = re.sub(r"^(?:theo|dựa (?:vào|trên)|trong) (?:các |những )?(?:tài liệu|thông tin)[^,.:]{0,40}[,:]\s*", "", o, flags=re.I)
    if not o or re.search(r"^không có(?!\w)|không (?:chứa|đề cập|cung cấp|nêu|tìm thấy|được nêu|có (?:thông tin|câu trả lời|đáp án|dữ liệu))|tài liệu", o, re.I): return None, []
    o = o[:1].upper() + o[1:]
    aw = set(tok(o)) - set(tok(q)) - STOP                      # nguồn = bài chứa nhiều từ của câu trả lời nhất
    best = max(docs, key=lambda d: len(aw & set(tok(d["title"] + " " + d["text"]))))
    nums = re.findall(r"\d+", o); src = " ".join(d["text"] for d in docs) + " " + q
    if any(n not in src for n in nums): return None, []       # con số không có trong tài liệu -> bỏ
    # Tên riêng không có trong tài liệu nghĩa là model tự nhớ ra, không được ghi là có nguồn
    have = set(tok(src + " " + " ".join(d["title"] for d in docs)))
    if any(tok(w)[0] not in have for w in re.findall(r"(?<=\s)[^\W\d_a-zà-ỹđ]\w*", unicodedata.normalize("NFC", o))): return None, []
    return o, [best["title"]]
