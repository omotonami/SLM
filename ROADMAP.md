# SLM – Lộ trình tổng thể & tracking

Cập nhật: 2026-12-25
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

## Chặng 2 – LoRA chung v1 ❌ (đã bỏ: "đạt ngưỡng" là do eval yếu)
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

**Đính chính 2026-12-25:** eval cũ chỉ có 8 câu expert và 10 câu chat khác nhau. Trên 80 câu tự nhiên mới, v1 chỉ đạt 48% và làm hỏng tiếng Việt của model gốc.

## Chặng 3 – SLM bản dùng được ✅ (stage3/)
- ✅ Eval mới: 144 câu để chỉnh + 80 câu chấm cuối, không câu nào trùng nhau
- ✅ slm_core: Qwen3.5-2B gốc + prompt hội thoại + quy tắc + bộ đọc giờ/ngày → **95% (76/80)**, v1 48%
- ✅ RAM đỉnh khi chạy bằng CPU: ~1,5 GB (tắt cache prompt; để mặc định lên tới ~3,9 GB)
- ✅ App chat + ghi chú chạy offline (chay_slm.command)
- ▶️ **Dùng thật 1 tuần, gom câu sai**
- ⬜ Kiểm tra nhánh chuyên gia 9B trong app
- ✅ Kho Wikipedia offline 245 MB: hỏi kiến thức đúng 42/50 câu mới (không kho: 21/50)

## Chặng 3b – LoRA theo nghề ⬜ (chỉ làm khi prompt + quy tắc không đủ)
- ⬜ Chốt 2–3 nghề pilot; thử prompt + kho tài liệu nghề trước, LoRA sau
- ⬜ Nếu train: LR ≤ 2e-5, chấm bằng eval_final, phải thắng bản gốc mới dùng

## Chặng 4 – App & thiết bị ⬜
- ⬜ Chốt RAM tối thiểu, tier thiết bị
- ✅ APK 0.5: llama.cpp + lõi SLM + ghi chú + tự nhắc + kho Wikipedia (android/)
- ✅ Việc khó: chuyển câu hỏi sang app AI có sẵn trên máy, không dùng khóa API
- ✅ APK 0.6: tìm trên mạng (thời tiết, tin tức, Wikipedia), kho offline thành tùy chọn, mục Cài đặt
- ✅ Chạy thật trên Galaxy S20 FE: sẵn sàng sau 14 giây, 5/5 câu thử đúng
- ▶️ APK 0.7: tự tra khi hỏi thời tiết kiểu tự nhiên, hiểu câu nối "kiểm tra đi", "kết quả đâu" (chờ ký và thử trên máy thật)
- ▶️ **Dùng thật, gom câu sai**
- ⬜ iOS

## Nguyên tắc (chốt 2026-12-25)
SLM là sổ tay biết giao việc, không phải bách khoa toàn thư. Không tăng cỡ model. Kiến thức lấy từ mạng hoặc kho, việc khó chuyển app AI khác.

| Model | Dung lượng | Chọn đúng việc (80 câu) | Đọc tài liệu trả lời (50 câu) |
|---|---|---|---|
| **Qwen3.5-2B Q4 (đang dùng)** | 1.281 MB | 94% | 42 |
| Qwen3.5-2B Q3 | 1.107 MB | 96% | 41 |
| Qwen3.5-0.8B Q4 | 533 MB | 86% | 41 |
| Qwen3-0.6B Q8 | 639 MB | 74% | 42 |
| Gemma 3 1B Q4 | 806 MB | 58% | 37 |

0.8B trò chuyện kém (hay nhại câu, bịa lịch hẹn) nên chưa dùng. Tra kiến thức: kho 42, mạng 37, kho rồi mạng 44/50.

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
- 2026-12-25: Đo lại v1 bằng eval thật (48%), bỏ v1. Bản slm_core đạt 95%, có app chạy offline.
- 2026-12-25: SLM chạy offline trên Galaxy S20 FE. Kho Wikipedia đưa điểm kiến thức từ 21 lên 42/50.
- 2026-12-25: Bản 0.6. So 6 model, giữ 2B. Sửa lỗi lời nhắc có thể đến trễ.
- 2026-12-25: Bản 0.7. Lỗi từ dùng thật: "Tao đang ở Đà nẵng, mai mưa hay nắng" không được tra, model hứa tra rồi thôi. Thêm test_chat.js chạy lại đúng đoạn chat đó.
- 2026-12-25: Chốt lõi 0.7 là cuộc sống hàng ngày: ghi chú, mua sắm (mở Shopee/Tiki/Google theo món và tầm tiền), tin tức có tóm tắt của tòa soạn (RSS VnExpress, Tuổi Trẻ), tìm hiểu về X, tìm kiếm. Lĩnh vực khác tải thêm sau.
- 2026-12-25: Thêm test_that.js: chạy danh sách việc vụn hàng ngày (tin, thời tiết, tìm kiếm, mua sắm, làm theo yêu cầu, ghi nhớ) qua MODEL THẬT + mạng thật trong GitHub Actions (job thu_that). Từ nay sửa gì cũng phải qua bài này trước khi đưa Daipc. Thêm: tin theo mục, bản đồ, máy tính tiền và đổi đơn vị, ngày giờ, viết/dịch/tóm tắt tại máy, chặn câu trả lời Wikipedia lạc đề.
