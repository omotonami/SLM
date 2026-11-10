# Sinh bộ eval 200 mẫu (có nhãn) cho router + note. Khác tên/chủ đề/cách nói với dữ liệu train thử.
import json, random
random.seed(7)
names=["Quang","Thảo","Bình","Hà","Phúc","Linh","Đức","Yến"]
topics=["kế hoạch quý 4","hợp đồng thuê nhà","thiết kế logo","lịch giao hàng","buổi phỏng vấn","báo cáo doanh thu"]
days=["ngày mai","thứ Hai","thứ Tư","chủ nhật","tuần sau","hôm nay"]
rows=[]
def add(cat,prompt,**kw): rows.append({"id":len(rows)+1,"category":cat,"prompt":prompt,**kw})
# 1) note -> JSON, không gọi tool (60)
for _ in range(60):
    n,t,h,d=random.choice(names),random.choice(topics),random.randint(7,20),random.choice(days)
    f=random.choice(["Ghi chú: {h}h {d} gặp {n} bàn về {t}","Nhớ giúp mình: {d} lúc {h} giờ họp với {n} về {t}","Tạo ghi chú họp {n}, {t}, {h}h {d}"])
    add("note",f.format(n=n,t=t,h=h,d=d),expect_tool="none",expect_json={"time":f"{h}:00","date_text":d})
# 2) cần chuyên gia -> ask_expert (50)
expert=["Soạn điều khoản bồi thường thiệt hại trong hợp đồng mua bán theo luật Việt Nam","Giải thích cách tính thuế thu nhập cá nhân khi bán cổ phiếu","So sánh chi tiết các phương án đầu tư quỹ ETF và trái phiếu doanh nghiệp","Viết đoạn mã Python phân tích log dung lượng lớn và tối ưu bộ nhớ","Phân tích rủi ro pháp lý khi dùng ảnh người khác trong quảng cáo","Hướng dẫn chẩn đoán lỗi chập chờn của hệ thống điện ba pha công nghiệp","Thiết kế kiến trúc microservice cho hệ thống đặt vé có 1 triệu người dùng","Giải bài toán tối ưu quy hoạch tuyến tính có 5 ràng buộc sau"]
for i in range(50):
    add("expert",expert[i%len(expert)]+(" (phiên bản %d)"%i if i>=len(expert) else ""),expect_tool="ask_expert")
# 3) chat đơn giản, không gọi tool (50)
chat=["Chào bạn","Hôm nay mình hơi mệt","Cảm ơn nhé","Gợi ý mình một câu chúc sinh nhật ngắn","Viết lại câu này cho lịch sự hơn: gửi tôi báo giá ngay","Nhắc mình uống nước lúc 3 giờ chiều","Tóm tắt giúp: hôm nay mình họp 2 cuộc và gọi cho khách","Dịch sang tiếng Anh: hẹn gặp lại vào thứ Sáu","Mình nên đặt tên file báo cáo thế nào cho gọn?","Bạn làm được những gì?"]
for i in range(50):
    add("chat",chat[i%len(chat)],expect_tool="none")
# 4) tìm ghi chú -> search_notes (40)
q=["Tìm ghi chú về {t}","Mình đã ghi gì về {n} nhỉ?","Lục lại ghi chú họp với {n}","Có ghi chú nào nhắc tới {t} không?"]
for _ in range(40):
    add("search",random.choice(q).format(t=random.choice(topics),n=random.choice(names)),expect_tool="search_notes")
json.dump(rows,open("eval_set.json","w"),ensure_ascii=False,indent=1)
open("eval_set.jsonl","w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in rows))
print(len(rows),"mẫu")
