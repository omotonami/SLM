"""Đọc giờ và ngày trong câu tiếng Việt (có dấu hoặc không dấu). Chỉ dùng thư viện chuẩn.
parse(text, today) -> {"time": "H:MM"|None, "date_text": nguyên văn|None, "date": "YYYY-MM-DD"|None}"""
import re, unicodedata, datetime as D

def strip(s):
    """Bỏ dấu, giữ nguyên độ dài chuỗi NFC để vị trí ký tự khớp với câu gốc."""
    out = []
    for ch in unicodedata.normalize("NFC", s):
        d = unicodedata.normalize("NFD", ch)[0]
        out.append({"đ": "d", "Đ": "D"}.get(ch, d))
    return "".join(out)

PART = r"(?:sáng|trưa|chiều|tối|đêm|khuya)"
WD = r"(?:thứ\s?(?:hai|ba|tư|năm|sáu|bảy|bẩy|[2-7])|chủ nhật|cn)"
REL = r"(?:\s(?:tuần\s)?(?:này|sau|tới))?"
DATE = (rf"(?:{PART}\s)?(?:(?:ngày\s|mùng\s|mồng\s)?\d{{1,2}}[/-]\d{{1,2}}(?:[/-]\d{{2,4}})?(?!\d)"
        rf"|(?:ngày|mùng|mồng)\s\d{{1,2}}(?:\stháng\s(?:\d{{1,2}}|này|sau|tới))?(?![\d:h])"
        rf"|{WD}{REL}|hôm nay|ngày mai|mai mốt|ngày mốt|ngày kia|mốt|mai|nay"
        rf"|(?:cuối|đầu|giữa)\s(?:tuần|tháng|năm){REL}|(?:tuần|tháng|năm)\s(?:sau|tới|này))(?!\w)")
TIME = (rf"(?<![\d/:.])(?P<h>\d{{1,2}})(?:\s?(?:giờ|h|g(?=\d))\s?(?:(?P<kem>kém)\s?(?P<k>\d{{1,2}})|(?P<ruoi>rưỡi)|(?P<m>[0-5]?\d)(?![\d/])(?:\s?(?:phút|p))?)?"
        rf"|:(?P<m2>[0-5]\d)|\s(?P<ruoi2>rưỡi)(?=\s{PART}))(?!\w)(?:\s(?P<part>{PART}))?")
WDN = {"hai":0,"ba":1,"tu":2,"nam":3,"sau":4,"bay":5,"2":0,"3":1,"4":2,"5":3,"6":4,"7":5}

def parse(text, today=None, want_rest=False):
    text = unicodedata.normalize("NFC", text); today = today or D.date.today()
    plain = strip(text) == text
    c = lambda p: re.compile(strip(p) if plain else p, re.I)
    # 'g/h' là chữ thường nên bỏ dấu biểu thức không làm hỏng cú pháp regex
    t, date_text, part = None, None, None
    m = c(TIME).search(text)
    rest = text
    if m:
        h = int(m["h"]); mi = int(m["m"] or m["m2"] or 0)
        if m["ruoi"] or m["ruoi2"]: mi = 30
        if m["kem"]: h, mi = h - 1, 60 - int(m["k"])
        part = m["part"]
        end = m.end()
        # "9 giờ tối nay", "3h chiều thứ tư": buổi thuộc về cụm ngày phía sau nếu là "nay/mai"
        if part and re.match(r"\s(?:nay|mai)(?!\w)", text[end:], re.I): end = m.start("part")
        rest = text[:m.start()] + "\x00" * (end - m.start()) + text[end:]
        if h <= 24 and mi < 60: t = [h, mi]
    for d in c(rf"(?<!\w){DATE}").finditer(rest):
        s = d.group(0)
        if s == "Mai" and d.start() > 0: continue          # tên người
        if s.lower() in ("mốt", "mot", "nay") : 
            if s.lower() != "nay": continue
        date_text = s; rest = rest[:d.start()] + "\x00" * len(s) + rest[d.end():]; break
    if t:
        if not part and date_text:
            p = c(rf"^{PART}").match(date_text); part = p and p.group(0)
        if not part:
            p = c(rf"({PART})\s(?:lúc\s)?\x00").search(rest); part = p and p.group(1)
        h, p = t[0], strip(part or "").lower()
        if p == "chieu" and h < 12 or p == "toi" and h < 12 or p == "trua" and h < 4: h += 12
        elif p in ("dem", "khuya"): h = 0 if h == 12 else h + 12 if 7 <= h < 12 else h
        t = f"{h % 24}:{t[1]:02d}"
    date = resolve(date_text, today)
    if t and t.startswith("0:") and date and strip(part or "").lower() in ("dem", "khuya"):
        date = str(D.date.fromisoformat(date) + D.timedelta(1))   # 12h đêm nay = 0h ngày hôm sau
    out = {"time": t, "date_text": date_text, "date": date}
    if want_rest: out["rest"] = rest
    return out

def resolve(x, today):
    """Cụm ngày -> ngày dương lịch. Cụm mơ hồ (cuối tháng, tuần sau) trả None."""
    if not x: return None
    s = strip(x).lower()
    s = re.sub(r"^(sang|trua|chieu|toi|dem|khuya) ", "", s); s = re.sub(r"^(ngay|mung|mong) (?=\d)", "", s)
    try:
        if s in ("nay", "hom nay"): return str(today)
        if s in ("mai", "ngay mai"): return str(today + D.timedelta(1))
        if s in ("ngay mot", "ngay kia"): return str(today + D.timedelta(2))
        m = re.match(r"(\d+)[/-](\d+)(?:[/-](\d+))?$", s) or re.match(r"(\d+) thang (\d+)()$", s)
        if m:
            y = int(m[3]) if m[3] else today.year; y += 2000 if y < 100 else 0
            d = D.date(y, int(m[2]), int(m[1]))
            if not m[3] and d < today: d = D.date(y + 1, d.month, d.day)
            return str(d)
        m = re.match(r"(?:thu ?(\w+)|chu nhat|cn)(.*)$", s)
        if m:
            w = WDN[m[1]] if m[1] else 6
            monday = today - D.timedelta(today.weekday())
            if "tuan sau" in s or "tuan toi" in s: return str(monday + D.timedelta(7 + w))
            return str(today + D.timedelta((w - today.weekday()) % 7))
    except (ValueError, KeyError): pass
    return None
