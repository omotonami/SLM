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
Q = [(l.split("|")[0], "|".join(l.split("|")[1:])) for l in Q.split("\n")]
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--kb", action="store_true"); a.add_argument("--chi-tiet",action="store_true"); a.add_argument("--url", default="http://127.0.0.1:8090"); a.add_argument("--limit-sec", type=float, default=1e9); a = a.parse_args()
    slm_core.URL = a.url; fn = "out/kb_" + ("co" if a.kb else "khong") + ".json"; os.makedirs("out", exist_ok=True)
    R = json.load(open(fn)) if os.path.exists(fn) else {}; con = kb.connect() if a.kb else None; t0 = time.time()
    for q, rx in Q:
        if q in R: continue
        if time.time() - t0 > a.limit_sec: break
        src, docs, o = [], [], None
        if con: docs = kb.search(q, con); o, src = kb.answer(q, docs)
        if not o:
            r = slm_core.respond(q); o = r.get("answer") or "[" + r["route"] + "]"
        R[q] = {"tra_loi": o, "nguon": src, "tim_thay": [d["title"] for d in docs], "dung": bool(re.search(rx, o.lower()))}
    json.dump(R, open(fn, "w"), ensure_ascii=False, indent=1)
    if len(R) < len(Q): sys.exit(f"CÒN {len(Q)-len(R)}")
    for q, r in R.items():
        if not r["dung"]: print("XX", q, "=>", r["tra_loi"][:140].replace("\n", " "), "|", r["nguon"] or r["tim_thay"])
        elif a.chi_tiet and r["nguon"]: print("ok", q, "=>", r["tra_loi"][:140].replace("\n", " "), "|", r["nguon"])
    s = [r for r in R.values() if r["nguon"]]
    print(f"\nĐÚNG {sum(r['dung'] for r in R.values())}/{len(R)} | có nguồn {len(s)}, trong đó đúng {sum(r['dung'] for r in s)}")
