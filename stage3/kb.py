"""Kho kiến thức offline (SQLite FTS5) + trả lời dựa trên tài liệu. File kho: kho_kien_thuc.db (tạo bằng build_kb.py)."""
import math, os, re, sqlite3, unicodedata, zlib
import vn_time, slm_core
DB = os.environ.get("SLM_KB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "kho_kien_thuc.db"))
STOP = set("là gì ai nào đâu bao nhiêu mấy khi có không ở của và thì được cho biết hãy hỏi vậy nhỉ thế à ạ đã đang sẽ bị do bởi với các những một cái trong về từ ra vào nằm tên gọi như này đó kia hay hoặc ta nhất tại vì sao mình tôi bạn em xin giúp giải thích ngắn gọn la gi ai nao dau bao nhieu may khi co khong o cua va thi duoc cho biet".split())
_T = {a + b: c + d for a, b, c, d in [x for v in ("oa", "oe", "uy") for x in zip(v[0] * 5, {"a": "àáảãạ", "e": "èéẻẽẹ", "y": "ỳýỷỹỵ"}[v[1]], {"o": "òóỏõọ", "u": "ùúủũụ"}[v[0]], v[1] * 5)]}
def norm(s):
    """Thống nhất kiểu đặt dấu: hoá -> hóa, thuỷ -> thủy (trừ 'quý')."""
    return re.sub(r"(?<!q)(?:" + "|".join(_T) + r")(?!\w)", lambda m: _T[m[0]], unicodedata.normalize("NFC", s).lower())
tok = lambda s: re.findall(r"\w+", norm(s))
plain = lambda s: vn_time.strip(s).lower()
def ready(): return os.path.exists(DB)
def connect(path=None): return sqlite3.connect(f"file:{path or DB}?mode=ro", uri=True, check_same_thread=False)

FACT = (r"là gì|là ai|ở đâu|nằm ở|năm nào|ngày nào|khi nào|bao nhiêu|mấy (?:tỉnh|nước|người|năm|tầng|hành tinh)|(?:^|\s)ai (?:là|đã|phát minh|sáng tác|viết|tìm ra|sáng lập|vẽ|đặt)"
        r"|(?:nước|quốc gia|sông|núi|thành phố|tỉnh|con|loài|đảo|hồ|biển|châu lục|hành tinh|đại dương|vua|triều đại|ngôn ngữ|nguyên tố|ngọn núi|sa mạc) nào|nào (?:lớn|cao|dài|sâu|nhỏ|đông|nhanh|nặng|nhiều|ở|thuộc|của|viết|đầu|cuối|nổi tiếng)|^ai |phát hiện ra|thủ đô|tác giả|nghĩa là|do ai|của ai|thuộc (?:tỉnh|nước|châu)")
NOT = r"mình|tao|tui|tôi|bạn|em |anh ấy|dịch|viết (?:cho|giúp|một|hàm|bài|code)|gợi ý|kể (?:chuyện|một|mình)|tiếng (?:anh|nhật|hàn|trung|pháp)|thuế|lương|luật|thủ tục|khiếu nại|vay|lãi|bệnh|thuốc|đau|triệu chứng|hợp đồng|tính giúp|\d+\s*(?:cộng|trừ|nhân|chia|[-+*/x])\s*\d+"
def is_fact(text):
    return len(text) < 110 and bool(slm_core._rx(rf"(?:{FACT})", text).search(text)) and not slm_core._rx(rf"(?<!\w)(?:{NOT})", text).search(text)

def search(q, con, k=3):
    kw = [w for w in tok(q) if w not in STOP] or tok(q)
    nod = plain(q) == q.lower(); f = plain if nod else str.lower
    m = " OR ".join('"%s"' % w for w in dict.fromkeys(tok(plain(" ".join(kw)))))
    if not m: return []
    rows = con.execute("SELECT f.rowid, bm25(fts, 6.0, 1.0) b FROM fts f WHERE fts MATCH ? ORDER BY b LIMIT 120", (m,)).fetchall()
    big = {" ".join(x) for x in zip(kw, kw[1:])}; ks = set(kw); out = []
    for rid, b in rows:
        title, part, links, z = con.execute("SELECT title, part, links, body FROM doc WHERE id=?", (rid,)).fetchone()
        body = zlib.decompress(z).decode(); T = f(title); words = tok(f(title + " " + body)); ws = set(words); flat = " ".join(words)
        tw = [w for w in tok(re.sub(r"\(.*?\)", "", T)) if w not in STOP]
        s = 2 * sum(w in ws for w in ks) / len(ks) + 1.5 * (sum(g in flat for g in big) / len(big) if big else 0)
        if tw: s += 1.6 * sum(w in ks for w in tw) / len(tw) * min(1, len(tw) / max(1, len(ks)) + .4)
        out.append((s + .12 * math.log1p(links) + (.25 if part == 0 else 0), title, body))
    out.sort(key=lambda x: -x[0]); res, seen = [], {}
    for s, t, b in out:
        if seen.get(t, 0) >= 2: continue
        seen[t] = seen.get(t, 0) + 1; res.append({"score": round(s, 2), "title": t, "text": b})
        if len(res) == k: break
    return res

SYS = "Bạn trả lời câu hỏi bằng tiếng Việt, CHỈ dựa vào tài liệu được đưa. Trả lời thẳng vào câu hỏi trong 1 đến 2 câu, chép đúng tên riêng và con số trong tài liệu. Nếu tài liệu không chứa câu trả lời, chỉ in: KHÔNG CÓ"
def answer(q, docs, slot=None):
    """-> (câu trả lời, [tên bài]) hoặc (None, []) nếu tài liệu không có đáp án."""
    docs = [d for d in docs if d["score"] >= 1.8]            # không khớp đủ thì đừng đưa cho model
    if not docs: return None, []
    ctx = "\n\n".join(f"[{i}] {d['title']}\n{d['text'][:1100]}" for i, d in enumerate(docs, 1))
    o = slm_core.complete([{"role": "system", "content": SYS}, {"role": "user", "content": f"Tài liệu:\n{ctx}\n\nCâu hỏi: {q}"}], max_tokens=160, slot=slot)
    if not o or re.search(r"không có|không (?:chứa|đề cập|cung cấp|nêu|tìm thấy)|tài liệu", o, re.I): return None, []
    o = re.sub(r"\s*\[\d\]|\*\*", "", o).strip()
    aw = set(tok(o)) - set(tok(q)) - STOP                      # nguồn = bài chứa nhiều từ của câu trả lời nhất
    best = max(docs, key=lambda d: len(aw & set(tok(d["title"] + " " + d["text"]))))
    nums = re.findall(r"\d+", o); src = " ".join(d["text"] for d in docs) + q
    if any(n not in src for n in nums): return None, []       # con số không có trong tài liệu -> bỏ
    # Tên riêng không có trong tài liệu nghĩa là model tự nhớ ra, không được ghi là có nguồn
    have = set(tok(src + " " + " ".join(d["title"] for d in docs)))
    if any(tok(w)[0] not in have for w in re.findall(r"(?<=\s)[^\W\d_a-zà-ỹđ]\w*", unicodedata.normalize("NFC", o))): return None, []
    return o, [best["title"]]
