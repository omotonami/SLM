# SLM Việt cho Android
Android 8 trở lên (thư viện dựng cho Android 9, bản 8 chưa chắc chạy), chip 64-bit, nên có RAM từ 4 GB. Cài APK, mở app, bấm "Tải model" (1,28 GB, có kiểm tra SHA-256), sau đó dùng offline.
- `assets/core.js` là bản dịch của `stage3`; `gen_js.py` xuất luật và prompt sang `data.js`; `test_giong.py` kiểm tra hai bản cho kết quả giống nhau (3288 câu)
- `src/vn/slm/Main.java`: tải model, chạy llama-server (llama.cpp b12110) trên 127.0.0.1
- `build.sh`: dựng APK. Giữ file `slm.keystore` để bản sau cài đè được; không đưa file này lên git
Chưa có: kho Wikipedia, model lớn cho câu khó. Chưa chạy thử trên máy thật.
