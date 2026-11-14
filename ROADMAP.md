# SLM – Lộ trình tổng thể & tracking

Cập nhật: 2026-11-14 19:40
Ký hiệu: ✅ xong · ▶️ ĐANG CHẠY · ⬜ chưa làm · ⏸ hoãn

## Mục tiêu
SLM tiếng Việt chạy offline trên thiết bị local: Qwen3.5-2B Q4_K_M + LoRA chung + LoRA theo nghề. SLM tự làm router bằng tool call (`ask_expert`, `search_notes`, ghi chú JSON). Train trên MacBook M1 16GB.

## Chặng 0 – Nghiên cứu & thiết kế ✅
- ✅ Đánh giá khả thi, tài liệu kế hoạch, design doc (docs/01–04)
- ✅ Quyết định: merge LoRA hoãn sang v2

## Chặng 1 – Dựng nền & chứng minh pipeline ✅
- ✅ Cài llama.cpp, venv Python 3.12, mlx-lm
- ✅ Benchmark M1: Qwen3.5-2B (1.18 GiB, pp512 551 t/s, tg128 37 t/s) vs Gemma 4 E2B (2.88 GiB, pp512 ~1207, tg128 31.7)
- ✅ Chốt base: **Qwen3.5-2B Q4_K_M**
- ✅ Pipeline LoRA: train MLX → PEFT → GGUF → llama.cpp chạy được
- ✅ Bộ eval 200 mẫu + run_eval.py (kết quả toy adapter: note 12%, expert 94%, chat 100%, search 0% → overfit, đúng dự kiến)
- ⬜ (tồn) Đo RAM đỉnh của Qwen: `bash 03_ram.sh`
- ⬜ (tồn) Test trên máy Android thật

## Chặng 2 – Dữ liệu + LoRA chung v1 ✅ (xong, đạt ngưỡng)
- ✅ 2.1 make_data.py → programmatic.jsonl
- ✅ 2.2 Teacher Qwen3.5-9B (llama-server :8081)
- ✅ 2.3 gen_teacher.py: 1457 câu chat
- ✅ 2.4 build_dataset.py: 8077 mẫu (train 7755 / valid 161 / test 161)
- ✅ 2.5 Train v1 (rank 16, scale 20, LR 1e-4, 6000 iter): bản cuối bị train quá đà → JSON tool_call vỡ (expert 8%)
- ✅ 2.6 Chọn checkpoint sớm **iter 2000** (adapters/ck_0002000), convert GGUF
- ✅ 2.7 Eval checkpoint 2000: note 100%, expert 92% (miss 8%), chat 90% (over-call 5%), search 100% → ĐẠT cả 3 ngưỡng
- ⬜ 2.8 (tuỳ chọn) Train lại LR 2e-5, ~2500 iter để ổn định hơn; tăng đa dạng expert/search (tập train chỉ ~200 câu expert khác nhau)
- ⬜ 2.9 Push data + kết quả lên GitHub, cập nhật Miro

Bài học: LR 1e-4 + scale 20 quá cao (mặc định mlx-lm là 1e-5). Luôn chọn checkpoint theo eval, không mặc định lấy bản cuối.

▶️ **BƯỚC TIẾP THEO: Chặng 3 – LoRA theo nghề** (và xử lý tồn chặng 1: đo RAM, test Android)

## Chặng 3 – LoRA theo nghề ▶️ (sắp bắt đầu)
- ⬜ Chốt 2–3 nghề pilot
- ⬜ Dữ liệu + train LoRA từng nghề, eval riêng
- ⬜ Cơ chế load/swap adapter trong app

## Chặng 4 – App & thiết bị ⬜
- ⬜ Chốt RAM tối thiểu, tier thiết bị
- ⬜ Tích hợp llama.cpp (thinking tắt), tool-call router
- ⬜ Kết nối `ask_expert` tới model lớn (chốt model & vị trí server)
- ⬜ Test thật Android/iOS

## Chặng 5 (v2) – Merge & tối ưu ⏸
- ⏸ Merge LoRA chung vào base, quantize lại, đo lại

## Quyết định còn mở
1. Nghề pilot
2. Teacher server đặt đâu
3. RAM tối thiểu của thiết bị
4. Model lớn mặc định cho `ask_expert`

## Nhật ký
- 2026-11-10: Teacher 9B chạy ổn (~10 t/s), gen_teacher đang chạy 1457 prompt.
- 2026-11-14: Train v1 xong; bản 6000 iter hỏng, chọn checkpoint 2000 đạt cả 3 ngưỡng eval.
