"""Đo độ đúng kiến thức, 50 câu. python3 eval_kb.py [--kb] [--url http://127.0.0.1:8090] [--limit-sec N]"""
import argparse, json, os, re, sys, time
import slm_core, kb
Q = """thủ đô của Úc là gì|canberra
sông nào dài nhất Việt Nam nằm hoàn toàn trong nước|đồng nai
ngọn núi nào cao nhất Việt Nam|phan ?xi ?păng|fansipan
ai là tác giả Truyện Kiều|nguyễn du
chiến thắng Điện Biên Phủ diễn ra năm nào|1954
ai sáng tác bài Tiến quân ca|văn cao
hành tinh nào lớn nhất hệ Mặt Trời|sao mộc|mộc tinh
nguyên tố hoá học có ký hiệu Fe là gì|sắt
ai phát minh ra điện thoại|bell
quốc gia nào có diện tích lớn nhất thế giới|nga
tác phẩm Tắt đèn do ai viết|ngô tất tố
vịnh Hạ Long thuộc tỉnh nào|quảng ninh
vua nào dời đô về Thăng Long|lý thái tổ|lý công uẩn
triều đại phong kiến cuối cùng của Việt Nam là gì|nguyễn
ai là người đầu tiên đặt chân lên Mặt Trăng|armstrong
sa mạc nào lớn nhất thế giới tính cả vùng cực|nam cực
đại dương nào lớn nhất thế giới|thái bình dương
thủ đô của Canada là gì|ottawa
ai vẽ bức Mona Lisa|vinci
nước nào tổ chức World Cup 2018|nga
Hồ Gươm nằm ở quận nào của Hà Nội|hoàn kiếm
đơn vị tiền tệ của Nhật Bản là gì|yên|yen
thành phố nào là thủ đô của Thổ Nhĩ Kỳ|ankara
ai tìm ra thuyết tương đối|einstein
hang động nào lớn nhất thế giới|sơn đoòng
kim loại nào ở thể lỏng ở nhiệt độ phòng|thuỷ ngân|thủy ngân
Nam Cao là tác giả của truyện ngắn nổi tiếng nào|chí phèo|lão hạc|đời thừa
Chiến tranh thế giới thứ hai kết thúc năm nào|1945
châu lục nào nhỏ nhất thế giới|úc|đại dương|đại lục
bộ phận nào của tế bào chứa ADN|nhân
ai lãnh đạo khởi nghĩa Lam Sơn|lê lợi
Hai Bà Trưng khởi nghĩa năm nào|40
thủ đô của Brasil là gì|bras[ií]lia
ngôn ngữ chính thức của Brasil là gì|bồ đào nha
Phố cổ Hội An thuộc tỉnh hoặc thành phố nào|quảng nam|đà nẵng
quần đảo Hoàng Sa nằm ở biển nào|biển đông
tháp Eiffel nằm ở đâu|paris
ai sáng lập Microsoft|gates|allen
vi khuẩn lao do ai phát hiện|koch
loài động vật nào lớn nhất thế giới|cá voi xanh
chùa Một Cột nằm ở đâu|hà nội
nhà thơ nào viết bài Đất Nước trích Mặt đường khát vọng|nguyễn khoa điềm
quốc gia nào nhỏ nhất thế giới|vatican|va-ti-căng
Alexander Fleming phát hiện ra gì|penicilin|penicillin
nước nào đăng cai Thế vận hội Mùa hè 2020|nhật
ai là vị vua cuối cùng của Việt Nam|bảo đại
núi Phú Sĩ cao bao nhiêu mét|3[.,  ]?776
Văn Miếu Quốc Tử Giám được xây dựng dưới triều đại nào|lý
hồ nước ngọt nào sâu nhất thế giới|baikal|bai-can
kênh đào Suez nối biển nào với biển nào|hồng hải|biển đỏ"""
Q2 = """thủ đô của Đức là gì|berlin
thủ đô của Ai Cập là gì|cairo
Lý Thường Kiệt là ai|tướng|nhà lý
ai đánh thắng quân Thanh năm 1789|nguyễn huệ|quang trung
Hồ Chí Minh sinh năm nào|1890
Cách mạng Tháng Tám diễn ra năm nào|1945
sông Hương chảy qua thành phố nào|huế
Đà Lạt thuộc tỉnh nào|lâm đồng
cố đô Huế là kinh đô của triều đại nào|nguyễn
ai là tác giả Số đỏ|vũ trọng phụng
ai viết Dế Mèn phiêu lưu ký|tô hoài
Trịnh Công Sơn là ai|nhạc sĩ
nước nào đông dân nhất Đông Nam Á|indonesia
nguyên tố hóa học có ký hiệu Au là gì|vàng
số hiệu nguyên tử của oxy là bao nhiêu|8|tám
hành tinh nào gần Mặt Trời nhất|sao thủy|thủy tinh|sao thuỷ
Isaac Newton là người nước nào|anh
Marie Curie nổi tiếng vì phát hiện ra gì|radi|poloni|phóng xạ
Titanic chìm năm nào|1912
Chiến tranh thế giới thứ nhất bắt đầu năm nào|1914
Liên Hợp Quốc được thành lập năm nào|1945
trụ sở của Liên Hợp Quốc ở đâu|new york
Barack Obama là tổng thống thứ mấy của Hoa Kỳ|44
ai là tổng thống đầu tiên của Hoa Kỳ|washington
Vạn Lý Trường Thành nằm ở nước nào|trung quốc
Taj Mahal nằm ở đâu|ấn độ|agra
sông Nile chảy ra biển nào|địa trung hải
đỉnh Everest cao bao nhiêu mét|8[.,  ]?84[89]
nước nào có hình chiếc ủng|ý|italia
Beethoven là nhà soạn nhạc người nước nào|đức
Lionel Messi là cầu thủ người nước nào|argentina
Steve Jobs sáng lập công ty nào|apple
Python là gì|lập trình
vitamin C có tên hóa học là gì|ascorbic
ai phát minh ra máy hơi nước cải tiến|watt
AIDS do virus nào gây ra|hiv
Phú Quốc thuộc tỉnh nào|kiên giang|an giang
vườn quốc gia Cúc Phương nằm ở đâu|ninh bình|thanh hóa|hòa bình
cầu Long Biên bắc qua sông nào|sông hồng
Trần Hưng Đạo lãnh đạo cuộc kháng chiến chống quân nào|nguyên|mông
nhà Trần kéo dài từ năm nào đến năm nào|1225|1226|1400
Nguyễn Trãi viết tác phẩm nổi tiếng nào|bình ngô
ai soạn Tuyên ngôn độc lập của Việt Nam|hồ chí minh
đơn vị tiền tệ của Hàn Quốc là gì|won
ngôn ngữ chính thức của Áo là gì|đức
Kyoto từng là gì của Nhật Bản|đô
con vật nào chạy nhanh nhất trên cạn|báo
hồ nào lớn nhất Việt Nam là hồ tự nhiên|ba bể
quốc hoa của Nhật Bản là gì|anh đào|cúc
Kim Lân là tác giả của tác phẩm nào|làng|vợ nhặt"""
Q2 = [(l.split("|")[0], "|".join(l.split("|")[1:])) for l in Q2.split("\n")]
Q = [(l.split("|")[0], "|".join(l.split("|")[1:])) for l in Q.split("\n")]
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--kb", action="store_true"); a.add_argument("--web",action="store_true"); a.add_argument("--bo2",action="store_true"); a.add_argument("--phan",default="0/1"); a.add_argument("--chi-tiet",action="store_true"); a.add_argument("--url", default="http://127.0.0.1:8090"); a.add_argument("--limit-sec", type=float, default=1e9); a = a.parse_args()
    slm_core.URL = a.url; i, n = map(int, a.phan.split("/")); Q = (Q2 if a.bo2 else Q)[i::n]; fn = f"out/kb_{int(a.kb)}{int(a.web)}{int(a.bo2)}{i}.json"; os.makedirs("out", exist_ok=True)
    R = json.load(open(fn)) if os.path.exists(fn) else {}; con = kb.connect() if a.kb else None; t0 = time.time()
    for q, rx in Q:
        if q in R: continue
        if time.time() - t0 > a.limit_sec: break
        src, docs, o, kb.RAW[0] = [], [], None, None
        if con: docs = kb.search(q, con); o, src = kb.answer(q, docs)
        if a.web and not o:
            import web
            try: docs = web.search(q); o, src = kb.answer(q, docs)
            except OSError as e: print('MẠNG LỖI', e)
        if not o:
            r = slm_core.respond(q); o = r.get("answer") or "[" + r["route"] + "]"
        R[q] = {"tra_loi": o, "nguon": src, "tim_thay": [d["title"] for d in docs], "tho": kb.RAW[0], "doan_dung": any(re.search(rx, d["text"].lower()) for d in docs), "dung": bool(re.search(rx, o.lower()))}
    json.dump(R, open(fn, "w"), ensure_ascii=False, indent=1)
    if len(R) < len(Q): sys.exit(f"CÒN {len(Q)-len(R)}")
    for q, r in R.items():
        if not r["dung"]: print("XX", q, "=>", r["tra_loi"][:140].replace("\n", " "), "|", r["nguon"] or r["tim_thay"], "| đoạn đúng:", r["doan_dung"], "| thô:", (r["tho"] or "")[:160].replace("\n", " "))
        elif a.chi_tiet and r["nguon"]: print("ok", q, "=>", r["tra_loi"][:140].replace("\n", " "), "|", r["nguon"])
    s = [r for r in R.values() if r["nguon"]]
    print(f"\nPHẦN {a.phan} bộ {2 if a.bo2 else 1}: đoạn đúng {sum(r['doan_dung'] for r in R.values())} | ĐÚNG {sum(r['dung'] for r in R.values())}/{len(R)} | có nguồn {len(s)}, trong đó đúng {sum(r['dung'] for r in s)}")
