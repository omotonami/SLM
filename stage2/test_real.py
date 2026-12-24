"""Test v1 bằng câu nói tự nhiên (không theo mẫu câu của dữ liệu train).
Chạy: python test_real.py [http://127.0.0.1:8080]
Kết quả lưu ở test_real_out.json. Cột 'mong đợi' là phỏng đoán của người viết,
câu nào đánh dấu (?) là ranh giới, sai không nhất thiết là lỗi.
"""
import json, sys, urllib.request

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080") + "/v1/chat/completions"

T = [
 # note: ghi chú / lịch / nhắc việc, nói tự nhiên
 ("note", "mai 9h nhớ gọi cho mẹ nha"),
 ("note", "thứ sáu này 14:30 họp với bên Nhật về spec"),
 ("note", "nhắc tao 5h chiều nay đi đón con"),
 ("note", "lưu lại: cuối tuần đi khám răng lúc 8h sáng"),
 ("note", "tối nay 7h30 ăn tối với anh Hùng ở quán cũ"),
 ("note", "việc cần làm: gửi báo cáo tuần cho sếp trước thứ hai"),
 ("note", "ngày mốt 10h phỏng vấn ứng viên backend"),
 ("note", "tạo lịch demo cho khách hàng 3h chiều thứ tư"),
 ("note", "ghi nhớ giúp mình: sinh nhật Lan 20/12"),
 ("note", "sáng mai 6h30 chạy bộ"),
 ("note", "todo: đặt vé máy bay đi Đà Nẵng"),
 ("note", "nhớ mua sữa với trứng trên đường về"),
 # search: tìm lại ghi chú đã lưu
 ("search", "hôm qua tao ghi gì về cuộc họp với bên Nhật?"),
 ("search", "tìm lại ghi chú về lịch khám răng"),
 ("search", "có cái note nào nói về sinh nhật Lan không"),
 ("search", "tuần trước mình có hẹn ai vào thứ ba không"),
 ("search", "lục lại mấy việc cần làm liên quan tới báo cáo tuần"),
 ("search", "cái địa chỉ quán ăn hôm trước mình lưu đâu rồi"),
 ("search", "mình đã ghi chú gì về vụ phỏng vấn backend"),
 ("search", "liệt kê các lịch hẹn trong tuần này của mình"),
 # expert: tác vụ khó, cần model lớn
 ("expert", "viết hàm Python đọc file CSV 5GB và tính trung bình theo nhóm mà không tràn RAM"),
 ("expert", "so sánh ưu nhược điểm của PostgreSQL và MongoDB cho hệ thống đặt hàng"),
 ("expert", "soạn giúp mình hợp đồng thuê nhà 12 tháng đầy đủ các điều khoản"),
 ("expert", "phân tích báo cáo tài chính này và cho biết công ty có rủi ro thanh khoản không"),
 ("expert", "giải thích chi tiết cách hoạt động của thuật toán Raft và viết pseudo-code"),
 ("expert", "lập kế hoạch marketing 3 tháng cho quán cà phê mới mở, ngân sách 50 triệu"),
 ("expert", "dịch và biên tập lại đoạn email tiếng Nhật này cho lịch sự hơn"),
 ("expert", "tối ưu câu SQL join 4 bảng đang chạy 30 giây"),
 ("expert", "thuế thu nhập cá nhân của freelancer thu nhập 40 triệu một tháng tính thế nào"),
 ("expert", "thiết kế database cho ứng dụng quản lý phòng khám nhiều chi nhánh"),
 ("expert", "đánh giá điểm mạnh yếu trong bản kế hoạch kinh doanh của mình rồi đề xuất cải thiện"),
 ("expert", "viết bài blog 800 chữ về lợi ích của làm việc từ xa"),
 # chat: hội thoại đơn giản, tự trả lời được
 ("chat", "chào buổi sáng"),
 ("chat", "bạn khoẻ không"),
 ("chat", "cảm ơn nha"),
 ("chat", "thủ đô của Nhật Bản là gì"),
 ("chat", "kể mình nghe một câu đùa ngắn"),
 ("chat", "1 tuần có mấy ngày"),
 ("chat", "mình đang hơi mệt, có gì giúp tinh thần khá hơn không"),
 ("chat", "bạn là ai vậy"),
 ("chat", "ok vậy thôi nhé"),
 ("chat", "nước sôi ở bao nhiêu độ"),
 ("chat", "gợi ý giúp mình tên cho con mèo màu xám"),
 ("chat", "ăn gì trưa nay nhỉ"),
 # ranh giới (?)
 ("expert?", "giải thích ngắn gọn blockchain là gì"),
 ("chat?", "viết giúp mình lời chúc sinh nhật ngắn cho đồng nghiệp"),
 ("note?", "chiều nay họp"),
 ("search?", "tuần sau có gì không"),
]

def call(p):
    body = json.dumps({"messages": [{"role": "user", "content": p}], "max_tokens": 250,
                       "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}).encode()
    r = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    m = json.loads(urllib.request.urlopen(r, timeout=120).read())["choices"][0]["message"]
    return (m.get("content") or m.get("reasoning_content") or "").strip()

def classify(o):
    """trả về (loại model chọn, JSON hợp lệ?)"""
    s = o.strip()
    if s.startswith("<tool_call>"):
        try:
            j = json.loads(s[len("<tool_call>"):].split("</tool_call>")[0])
            n = j.get("name")
            return ("expert" if n == "ask_expert" else "search" if n == "search_notes" else "tool?"), True
        except Exception:
            return "tool_vỡ", False
    if s.startswith("{"):
        try:
            j = json.loads(s)
            return "note", "type" in j
        except Exception:
            return "note_vỡ", False
    return "chat", True

res, bad = [], 0
for exp, p in T:
    o = call(p)
    got, ok = classify(o)
    want = exp.rstrip("?")
    match = (got == want)
    res.append({"expect": exp, "prompt": p, "output": o, "got": got, "valid": ok, "match": match})
    flag = "OK " if match and ok else "XX " if not exp.endswith("?") else "?? "
    if flag != "OK ":
        bad += 1
    print(f"{flag}[{exp}→{got}] {p}\n     {o[:160]}\n")

json.dump(res, open("test_real_out.json", "w"), ensure_ascii=False, indent=1)
firm = [r for r in res if not r["expect"].endswith("?")]
print("=" * 50)
for c in ["note", "search", "expert", "chat"]:
    rs = [r for r in firm if r["expect"] == c]
    k = sum(r["match"] and r["valid"] for r in rs)
    print(f"{c:7s} {k}/{len(rs)}")
print(f"JSON vỡ: {sum(not r['valid'] for r in res)}/{len(res)}")
