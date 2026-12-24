# SLM Việt (bản dùng được)
Chạy: bấm đúp `chay_slm.command`, hoặc `python3 slm_app.py`, rồi mở http://127.0.0.1:7860.
Cần: `llama-server` (brew install llama.cpp) và model trong `../stage1/models`.

- `slm_core.py`: Qwen3.5-2B (gốc, không LoRA) + system prompt + 12 ví dụ hội thoại + lớp quy tắc phân biệt câu kể với câu hỏi
- `vn_time.py`: đọc giờ và ngày tiếng Việt, có dấu hoặc không dấu
- `slm_app.py`, `app.html`: chat, lưu/tìm ghi chú (`ghi_chu.json`), gọi model 9B khi câu khó
- `eval_v2.json` (144 câu, đã dùng khi chỉnh), `eval_final.json` (80 câu, viết sau khi khóa code), `run_eval_v2.py`

Chấm: `python3 run_eval_v2.py TEN --core --set eval_final.json --url http://127.0.0.1:8090` (khi app đang chạy)

| eval_final (80 câu) | note | search | expert | chat | tổng |
|---|---|---|---|---|---|
| LoRA v1 (ckpt 2000) | 10/20 | 9/20 | 11/20 | 8/20 | 48% |
| slm_core | 20/20 | 18/20 | 19/20 | 19/20 | **95%** |

Điểm chat chỉ đo "chọn đúng cách trả lời", KHÔNG đo kiến thức đúng sai. Model 2B vẫn trả lời sai kiến thức
(ví dụ người phát minh bóng đèn, "cảm ơn" tiếng Nhật).
