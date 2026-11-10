"""Chặng 2 - sinh dữ liệu SFT bằng chương trình (nhãn tự động, luôn đúng).
Sinh: note JSON, ask_expert, search_notes, và DANH SÁCH CÂU HỎI chat (trả lời do teacher sinh ở gen_teacher.py).
Tên/chủ đề/khuôn câu TÁCH RIÊNG với bộ eval (eval dùng 8 tên, 6 chủ đề, 3 khuôn note, 4 khuôn search riêng).
Dùng: python make_data.py [N_NOTE N_EXPERT N_SEARCH N_CHAT]   (mặc định 6000 3000 2500 2500)
"""
import json, random, sys, os
random.seed(2026)
N_NOTE,N_EXP,N_SEARCH,N_CHAT=[int(x) for x in sys.argv[1:5]] if len(sys.argv)>=5 else (6000,3000,2500,2500)
NAMES="Nam Lan Hùng Mai Tú Hoa Dũng Trang Sơn Ngọc Khoa Vy Tâm Hiếu Oanh Long Chi Tuấn Nhung Khánh Loan Huy Thu An Bảo Cường Giang Hải Kiên Lực Minh Nga Phong Quân Trinh Uyên Vân Xuân Thịnh Duyên".split()
TOPICS=["báo giá lô hàng","hợp đồng bảo trì","nghiệm thu dự án","chương trình khuyến mãi","lịch tập huấn","đơn đặt hàng mới","kế hoạch marketing","tuyển dụng nhân sự","bảo hành thiết bị","ngân sách tháng này","demo sản phẩm","giáo án tuần tới","kiểm tra an toàn điện","ra mắt cửa hàng","đối soát công nợ","khảo sát khách hàng","sửa mái nhà","thanh lý kho","họp phụ huynh","kế hoạch du lịch hè"]
ACTS=["họp","gặp","hẹn","gọi điện","phỏng vấn","làm việc","ăn trưa","trao đổi"]
DAYS=["hôm nay","mai","ngày mai","ngày kia","thứ Hai","thứ Ba","thứ Tư","thứ Năm","thứ Sáu","thứ Bảy","chủ nhật","tuần sau","cuối tuần","tháng sau"]
def rtime():
    k=random.choice(["h","hm","gio","ruoi","chieu","toi","sang"])
    if k=="h": h=random.randint(6,21); return f"{h}h",f"{h}:00"
    if k=="hm": h=random.randint(6,21); m=random.choice([15,30,45]); return f"{h}h{m}",f"{h}:{m}"
    if k=="gio": h=random.randint(6,21); return f"{h} giờ",f"{h}:00"
    if k=="ruoi": h=random.randint(6,20); return f"{h} giờ rưỡi",f"{h}:30"
    if k=="chieu": h=random.randint(1,6); return f"{h}h chiều",f"{h+12}:00"
    if k=="toi": h=random.randint(6,9); return f"{h} giờ tối",f"{h+12}:00"
    h=random.randint(6,11); return f"{h} giờ sáng",f"{h}:00"
EV=["{A} với anh {n} về {t} lúc {tm} {d}","{d} {tm} {A} chị {n} bàn {t}","Lịch: {A} {n} ({t}), {d}, {tm}","Thêm lịch {d} lúc {tm}: {A} với {n} về {t}","{tm} {d} mình có hẹn {A} cùng {n} về {t}","Lưu lại: {A} {n} chuyện {t} vào {d}, khoảng {tm}","Ghi giúp mình cuộc {A} với {n} ({t}) lúc {tm}, {d}","Đặt lịch {A} với bạn {n} về {t}, {d} {tm}"]
EV_NOTIME=["Hẹn {A} với {n} về {t} {d}","Thêm lịch {d}: {A} {n} bàn {t}"]
RM=["Đặt nhắc {task} lúc {tm} {d}","Nhắc việc: {task}, {d} {tm}","Báo thức {tm} {d} để {task}"]
TASKS=["gửi báo cáo","nộp hồ sơ","thanh toán tiền điện","gọi lại cho khách","mua quà sinh nhật","đóng học phí","kiểm tra kho","đặt vé tàu","tái khám xe","đổi mật khẩu"]
TODO=["Việc cần làm: {task} trước {d}","Thêm việc: {task} ({d})","Cần {task} vào {d}"]
def title(a,n,t): return f"{a.capitalize()} với {n} về {t}"
def note():
    k=random.random()
    if k<0.62:
        n,t,a,d=random.choice(NAMES),random.choice(TOPICS),random.choice(ACTS),random.choice(DAYS)
        if random.random()<0.12:
            p=random.choice(EV_NOTIME).format(A=a,n=n,t=t,d=d); tm=None
        else:
            sp,tm=rtime(); p=random.choice(EV).format(A=a,n=n,t=t,d=d,tm=sp)
        return p,{"type":"event","title":title(a,n,t),"time":tm,"date_text":d}
    if k<0.82:
        sp,tm=rtime(); d=random.choice(DAYS); task=random.choice(TASKS)
        return random.choice(RM).format(task=task,tm=sp,d=d),{"type":"reminder","title":task.capitalize(),"time":tm,"date_text":d}
    d=random.choice(DAYS); task=random.choice(TASKS)
    return random.choice(TODO).format(task=task,d=d),{"type":"todo","title":task.capitalize(),"time":None,"date_text":d}
VERB=["Soạn","Giải thích chi tiết","Phân tích rủi ro của","So sánh chi tiết","Hướng dẫn từng bước","Thiết kế","Viết mã cho","Tư vấn chuyên sâu về","Lập kế hoạch chi tiết cho","Đánh giá tính khả thi của"]
SUBJ=["điều khoản phạt vi phạm trong hợp đồng lao động theo luật Việt Nam","quy trình thành lập công ty TNHH và nghĩa vụ thuế","cách tính thuế giá trị gia tăng cho hộ kinh doanh","thủ tục thừa kế đất đai khi không có di chúc","phương án vay thế chấp mua nhà lãi suất thả nổi","danh mục đầu tư cổ phiếu và trái phiếu dài hạn","hệ thống đặt hàng chịu tải 100 nghìn người dùng","thuật toán tìm đường ngắn nhất trên đồ thị lớn","chương trình Python xử lý file CSV hàng triệu dòng","truy vấn SQL tối ưu cho báo cáo doanh thu nhiều bảng","kiến trúc bảo mật cho ứng dụng thanh toán","hệ thống làm mát nhà xưởng công suất lớn","mạch điều khiển động cơ ba pha có biến tần","bài toán quy hoạch tuyến tính nhiều ràng buộc","mô hình dự báo doanh số theo mùa","hợp đồng đại lý độc quyền với nhà phân phối nước ngoài","quy định bản quyền khi dùng nhạc trong video bán hàng","kế hoạch chuyển đổi số cho chuỗi cửa hàng nhỏ","quy trình xử lý khiếu nại bảo hành có yếu tố pháp lý","phân tích báo cáo tài chính của công ty niêm yết"]
def expert():
    p=f"{random.choice(VERB)} {random.choice(SUBJ)}"
    return p,'<tool_call>{"name":"ask_expert","arguments":{"question":%s}}</tool_call>'%json.dumps(p,ensure_ascii=False)
SQ=["Tìm lại ghi chú {x}","Hôm trước mình ghi gì về {x}?","Ghi chú liên quan tới {x} đâu rồi?","Mở lại ghi chú về {x} giúp mình","Mình có lưu gì về {x} không nhỉ?","Tra giúp ghi chú {x}","Cho mình xem các ghi chú nhắc đến {x}"]
def search():
    x=random.choice(TOPICS) if random.random()<.6 else random.choice(NAMES)
    p=random.choice(SQ).format(x=x)
    return p,'<tool_call>{"name":"search_notes","arguments":{"query":%s}}</tool_call>'%json.dumps(x,ensure_ascii=False)
SUBJ2=["Khách hàng","Bên giao hàng","Anh Hùng","Cô giáo","Cửa hàng","Đội kỹ thuật","Nhà cung cấp","Chị Lan","Phòng kế toán","Mình","Bạn bè mình","Hàng xóm","Quán cà phê gần nhà","Công ty","Bộ phận chăm sóc khách hàng"]
PRED=["chưa nhận được hàng đặt hôm qua","muốn đổi lịch hẹn sang tuần sau","đã gửi báo giá nhưng chưa có phản hồi","bị trễ chuyến xe nên đến muộn","cần thêm thời gian để hoàn thành báo cáo","rất hài lòng với dịch vụ lần này","đề nghị giảm giá cho đơn hàng lớn","sẽ gọi lại vào cuối giờ chiều","đang kiểm tra lại số liệu tháng này","không thể tham dự buổi họp sáng mai","mong được hỗ trợ thêm về hóa đơn","vừa chuyển sang địa chỉ mới"]
SENT=[f"{a} {b}" for a in SUBJ2 for b in PRED]
INS=["Hãy viết lại câu sau cho lịch sự hơn: {s}","Dịch sang tiếng Anh giúp mình: {s}","Sửa lỗi chính tả và diễn đạt lại: {s}","Rút gọn câu này: {s}","Viết lại câu sau cho thân thiện hơn: {s}","Câu này nghe có ổn không: {s}","Đặt tiêu đề ngắn cho nội dung: {s}","Viết thành tin nhắn Zalo ngắn: {s}"]
FREE=["Chào buổi sáng","Hôm nay mình thấy khá căng thẳng","Cám ơn bạn nhiều","Bạn có thể hỗ trợ mình việc gì?","Cho mình một lời chúc cưới ngắn","Gợi ý tên cho một tiệm bánh nhỏ","Cho mình 3 ý tưởng bữa tối nhanh","Viết lời cảm ơn khách hàng ngắn gọn","Nói cho mình một mẹo ngủ ngon","Kể một câu chuyện cười ngắn","Giải thích ngắn gọn Wi-Fi là gì","Một tuần nên tập thể dục mấy buổi?","Giúp mình lên danh sách đồ mang đi công tác 2 ngày","Soạn tin nhắn xin nghỉ 1 ngày gửi quản lý","Mình nên mở đầu email gửi đối tác mới thế nào?","Làm sao để tập trung làm việc lâu hơn?","Cho mình vài câu hỏi để chuẩn bị đi phỏng vấn","Gợi ý cách chia sẻ công việc nhà cho gọn"]
def chatp():
    return random.choice(INS).format(s=random.choice(SENT)) if random.random()<.6 else random.choice(FREE)
os.makedirs("data",exist_ok=True)
def uniq(fn,n,cap=None):
    seen,out=set(),[]
    for _ in range(n*6):
        p,a=fn() if fn is not chatp else (chatp(),None)
        if p in seen: continue
        seen.add(p); out.append((p,a))
        if len(out)>=n: break
    return out
def msg(p,a): return {"messages":[{"role":"user","content":p},{"role":"assistant","content":a}]}
rows=[]
for p,a in uniq(note,N_NOTE): rows.append(msg(p,json.dumps(a,ensure_ascii=False)))
n1=len(rows)
for p,a in uniq(expert,N_EXP): rows.append(msg(p,a))
for p,a in uniq(search,N_SEARCH): rows.append(msg(p,a))
open("data/programmatic.jsonl","w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in rows))
cp=[p for p,_ in uniq(chatp,N_CHAT)]
open("data/chat_prompts.jsonl","w").write("\n".join(json.dumps({"prompt":p},ensure_ascii=False) for p in cp))
print("programmatic:",len(rows),"(note",n1,") | chat prompts:",len(cp))
