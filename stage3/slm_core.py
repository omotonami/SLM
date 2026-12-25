"""Lõi SLM tiếng Việt: Qwen3.5-2B quyết định loại yêu cầu + viết tiêu đề + trò chuyện; code lo giờ/ngày và cú pháp.
respond(câu) -> {"route": note|search|expert|chat, ...}"""
import json, re, urllib.request, datetime
import vn_time
URL = "http://127.0.0.1:8080"
SYSTEM = """Bạn là trợ lý AI tiếng Việt chạy ngay trên máy của người dùng và có công cụ tìm kiếm trên mạng. Với mỗi tin nhắn, chọn ĐÚNG MỘT trong 5 cách trả lời:
1. GHI CHÚ: người dùng kể một lịch hẹn, việc cần làm, điều cần nhớ, hoặc nhờ nhắc, nhờ lưu lại. In: {"type":"event|reminder|todo","title":"nội dung ngắn, bỏ giờ và ngày"}
2. TÌM GHI CHÚ: người dùng HỎI về lịch, việc, người gặp hoặc thông tin riêng của chính họ. In: <tool_call>{"name":"search_notes","arguments":{"query":"từ khóa"}}</tool_call>
3. CHUYÊN GIA: việc khó cần chuyên môn: viết code, luật, thuế, thủ tục, y tế, tài chính, kỹ thuật, soạn văn bản dài, lập kế hoạch, phân tích, thiết kế, giải toán. In: <tool_call>{"name":"ask_expert","arguments":{"question":"câu hỏi"}}</tool_call>
4. TRA MẠNG: hỏi sự thật, con số, người, nơi chốn, sản phẩm, cách làm, mẹo, tin mới, bất cứ điều gì cần thông tin đúng. Không trả lời theo trí nhớ. In: <tool_call>{"name":"search_web","arguments":{"query":"câu tìm kiếm ngắn, đủ ý, đúng dấu"}}</tool_call>
5. TRÒ CHUYỆN: chào hỏi, tâm sự, đùa, nghĩa của từ, phép tính nhỏ, dịch hoặc viết một câu ngắn. Trả lời thẳng bằng tiếng Việt tự nhiên, thân thiện, tối đa 3 câu, không markdown."""
S = lambda q: '<tool_call>{"name":"search_notes","arguments":{"query":"%s"}}</tool_call>' % q
X = lambda q: '<tool_call>{"name":"ask_expert","arguments":{"question":"%s"}}</tool_call>' % q
W = lambda q: '<tool_call>{"name":"search_web","arguments":{"query":"%s"}}</tool_call>' % q
N = lambda t, x: json.dumps({"type": t, "title": x}, ensure_ascii=False, separators=(",", ":"))
SHOTS = [
 ("chiều thứ ba 4h họp phụ huynh", N("event", "Họp phụ huynh")),
 ("Thủ đô nước Pháp là gì?", W("thủ đô nước Pháp")),
 ("thứ ba này mình có họp gì không", S("họp thứ ba")),
 ("viết macro Excel gộp nhiều sheet thành một", X("viết macro Excel gộp nhiều sheet thành một")),
 ("nhớ mua gạo", N("todo", "Mua gạo")),
 ("hôm nay vui quá", "Nghe vui ghê! Có chuyện gì hay kể mình nghe với."),
 ("lưu giúp: số tủ đồ phòng gym là 27", N("todo", "Số tủ đồ phòng gym là 27")),
 ("số tủ đồ phòng gym của mình là bao nhiêu nhỉ", S("số tủ đồ phòng gym")),
 ("bị phạt nguội thì khiếu nại ở đâu, cần giấy tờ gì", X("bị phạt nguội thì khiếu nại ở đâu, cần giấy tờ gì")),
 ("dịch sang tiếng Anh: hẹn gặp lại tuần sau", "See you next week."),
 ("10 giờ sáng mai gọi điện cho chú Tám", N("reminder", "Gọi điện cho chú Tám")),
 ("lam sao tay vet muc tren ao", W("cách tẩy vết mực trên áo")),
 ("một giờ có bao nhiêu phút", "Một giờ có 60 phút."),
]

def messages(text, history=()):
    m = [{"role": "system", "content": SYSTEM}]
    for u, a in SHOTS: m += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    for u, a in list(history)[-3:]: m += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    return m + [{"role": "user", "content": text}]

def complete(msgs, url=None, max_tokens=220, temperature=0, timeout=300, slot=None):
    b = json.dumps({**({} if slot is None else {"id_slot": slot}), "messages": msgs, "max_tokens": max_tokens, "temperature": temperature, "cache_prompt": True,
                    "chat_template_kwargs": {"enable_thinking": False}}).encode()
    r = urllib.request.Request((url or URL) + "/v1/chat/completions", b, {"Content-Type": "application/json"})
    m = json.load(urllib.request.urlopen(r, timeout=timeout))["choices"][0]["message"]
    o = m.get("content") or ""
    for t in m.get("tool_calls") or []: o += "<tool_call>" + json.dumps(t["function"], ensure_ascii=False)
    return o.strip()

# ---- Lớp quy tắc: câu KỂ/NHỜ GHI khác câu HỎI. Model nhỏ hay lẫn hai loại này, quy tắc thì không. ----
Q = (r"\?|(?<!\w)(?:gì|nào|đâu|mấy|bao nhiêu|bao lâu|ai|chưa|không|hả|nhỉ|tại sao|vì sao|làm sao|ra sao|thế nào|khi nào"
     r"|tìm|kiếm|tra|lục|liệt kê|xem|coi|check|mở lại|cho xem|danh sách)(?!\w)|(?<!\w)(?:sao|ko|k|hông|hong)\s*$")
LEAD = (r"^\s*(?:(?:bạn|em|ê|này|giúp|làm ơn)\s+)?(?:todo|to do|note(?: lại| dùm| giúp)*|ghi (?:nhớ|lại|chú|giúp|dùm)(?: lại| giúp| dùm| mình| tao)*"
        r"|lưu(?: lại| giúp| ý| dùm| mình)*|nhớ(?: giúp| là| dùm)*(?: mình| tao| tui| em)?|(?:đặt )?nhắc(?: nhở| giúp| việc)*(?: mình| tao| tui| em| anh| chị| tôi| tớ)?"
        r"|đặt (?:báo thức|lịch|hẹn)|(?:tạo|lên|thêm|đặt) (?:lịch|việc|hẹn)|việc cần làm|cần làm|thêm(?= ))(?!\w)\s*[:,\-]?\s*(?:là\s+)?")
KEEP = r"^\s*(?:đặt báo thức)"
def _rx(p, text):
    return re.compile(vn_time.strip(p) if vn_time.strip(text) == text else p, re.I)
# Chuyện riêng: chỉ tìm trong ghi chú, không bao giờ gửi lên mạng (so trên câu đã bỏ dấu)
PRIV = r"mat khau|(?<!\w)ma (?:khoa|pin|so|vach)|(?<!\w)(?:note|ghi chu)(?!\w)|(?:ho chieu|can cuoc|cccd|bang lai|the|tai khoan|xe|nha|tu do) (?:cua )?(?:minh|tao|tui|toi)(?!\w)|(?<!\w)(?:minh|tao|tui|toi) (?:co |da |dang )*(?:hen|note|ghi|luu|lich|hop|cat|de)(?!\w)"
def is_note(text, w):
    if _rx(LEAD, text).search(text) and not re.match(r"\s*(ghi chu|note) (nao|ve|co|cua|hom|gi)\b", vn_time.strip(text).lower()):
        # "nhắc tao xem lại hợp đồng" vẫn là ghi chú; "nhớ ... không?" là câu hỏi
        return not re.search(vn_time.strip(r"(\?|(?<!\w)(khong|chua|gi|dau|nhi|nao))\s*$"), vn_time.strip(text).lower())
    return bool(w["time"] or w["date_text"]) and not _rx(Q, text).search(text)
def title_of(text, rest):
    t = rest if _rx(KEEP, text).search(text) else _rx(LEAD, text).sub("", rest, 1)
    t = re.sub(r"(?:(?<!\w)(?:lúc|vào|khoảng|trước|ngày|buổi|đến hạn|vao|luc|truoc|khoang)\s*)?\x00+", " ", t)
    t = re.sub(r"^[\s,:;.\-]*(?:(?:là|nhớ|thì|la|nho)\s+)?|[\s,:;.\-]+$", "", re.sub(r"\s+", " ", t)); t = re.sub(r"\s+,", ",", t)
    return (t[:1].upper() + t[1:]) or text
def note(text, today, ty=None):
    w = vn_time.parse(text, today, True); t = title_of(text, w.pop("rest"))
    low = vn_time.strip(text).lower()
    if re.search(r"nhac|bao thuc", low[:25]): ty = "reminder"
    elif not ty: ty = "event" if w["time"] else "todo"
    return {"route": "note", "type": ty, "title": t, **w, "raw": text}

def interpret(text, o, today=None):
    """Đọc output thô của model. Không bao giờ hỏng vì JSON vỡ: câu gốc luôn được dùng làm dữ liệu dự phòng."""
    isn = is_note(text, vn_time.parse(text, today)); asks = bool(_rx(Q, text).search(text))
    hard = "ask_expert" in o and not (_rx(LEAD, text).search(text) or vn_time.parse(text, today)["time"])
    w = vn_time.parse(text, today)
    if isn and w["time"] and w["date_text"]: return note(text, today)
    if isn and not hard and ("search_notes" in o or "search_web" in o or "ask_expert" in o or _rx(LEAD, text).search(text)): return note(text, today)
    if "search_web" in o and re.search(PRIV, vn_time.strip(text).lower()): return {"route": "search", "query": text}
    if "search_web" in o:
        m = re.search(r'"query"\s*:\s*\\?"([^"\\]+)', o)
        return {"route": "web", "query": m[1] if m else text}
    if "ask_expert" in o: return {"route": "expert", "question": text}
    if "search_notes" in o:
        m = re.search(r'"query"\s*:\s*\\?"([^"\\]+)', o)
        return {"route": "search", "query": m[1] if m else text}
    if re.match(r'\W{0,3}"?type"?\W', o) or '"title"' in o:
        ty = re.search(r'"type"\s*:\s*"(event|reminder|todo)', o)
        return note(text, today, ty and ty[1])
    a = re.sub(r"\*\*|^#+ ", "", o).strip()
    if len(a) > 1 and a[0] == a[-1] == '"': a = a[1:-1]
    return {"route": "chat", "answer": a}

def respond(text, history=(), today=None, slot=None):
    return interpret(text, complete(messages(text, history), slot=slot), today or datetime.date.today())

if __name__ == "__main__":
    import sys
    print(json.dumps(respond(" ".join(sys.argv[1:])), ensure_ascii=False, indent=1))
