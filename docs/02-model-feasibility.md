# Đánh giá khả thi: dùng model có sẵn + quant 4-bit + RAG

Cập nhật: 2026-11-06

**Kết luận:** Hướng "model open-weight có sẵn + quant 4-bit + RAG, không tự distill" đúng cho AI offline trên máy cấu hình khá. Để thành một app phổ cập cho mọi người thì cần thêm: phân tầng thiết bị (có tầng máy yếu), runtime nhúng trong app, RAG nhẹ cho mobile, và bước fine-tune LoRA trước khi nghĩ đến distill.

## Kiểm tra thông tin model

| Nội dung | Kết quả | Ghi chú |
| --- | --- | --- |
| Qwen3.5 0.8B / 2B / 4B / 9B, Apache 2.0 | Đúng | Ra mắt 2/3/2026 |
| Đa ngôn ngữ (có tiếng Việt, Nhật) | Đúng | 201 ngôn ngữ theo model card; chất lượng tiếng Việt vẫn phải tự eval |
| Context 256K | Đúng nhưng dễ hiểu nhầm | 262,144 native; máy 16 GB thực tế chỉ dùng 8–32K vì KV cache |
| Thinking mode | Một nửa | Mặc định tắt trên bản nhỏ; bật lên thì chậm trên máy yếu |
| Qwen3.5-9B Q4 trên Mac 16 GB | Đúng | Bản Ollama ~6.6 GB |
| Gemma 4 12B | Bỏ | Lineup chính thức: E2B, E4B, 26B A4B, 31B |
| Gemma 4 E2B / E4B trên điện thoại | Đúng | Thiết kế cho edge, có vision, audio, function calling |

## Phân tầng thiết bị

| Tầng | Thiết bị | Model | Vai trò |
| --- | --- | --- | --- |
| T0 | Điện thoại 4–6 GB | Qwen3.5-0.8B / 2B hoặc Gemma 4 E2B | Chat ngắn, phân loại, tra cứu RAG |
| T1 | Điện thoại 8 GB+, laptop 8 GB | Qwen3.5-4B / Gemma 4 E4B | Dùng hằng ngày |
| T2 | Laptop 16 GB+ | Qwen3.5-9B | Tóm tắt dài, tài liệu, suy luận |
| Dự phòng | Cloud, chỉ khi user đồng ý | — | Tác vụ vượt sức model local |

## Lỗ hổng cần xử lý

1. **Kiến trúc app, không phải setup cá nhân.** LM Studio / Ollama / AnythingLLM dành cho người rành kỹ thuật. App cần nhúng runtime (llama.cpp, MLX Swift, LiteRT/MLC), tự nhận RAM để chọn model, tải model lần đầu.
2. **Phải có tầng máy yếu (T0).** Đa số người dùng ở Việt Nam là Android 4–6 GB và laptop 8 GB.
3. **Rủi ro runtime mobile với Qwen3.5.** Kiến trúc lai Gated DeltaNet có thể được hỗ trợ chậm trên runtime mobile. Gemma 4 E2B/E4B an toàn hơn cho T0/T1. Phải test trên máy thật.
4. **RAG trên điện thoại quá nặng.** BGE-M3 (~568M tham số) cộng LLM trên máy 4–6 GB sẽ hết RAM. Dùng embedding nhỏ đã quant, hoặc index sẵn phía server.

## Về "tạo ra SLM"

Chọn model + quant + RAG chưa phải "tự tạo SLM", nhưng là đúng cho v1. Bước giữa còn thiếu là **fine-tune LoRA/QLoRA** trên bản 2B–4B (một máy/GPU, vài giờ) để chỉnh giọng tiếng Việt, thuật ngữ, định dạng output. Distill chỉ đáng làm khi LoRA không còn cải thiện được.

## Eval cần mở rộng

- Bộ câu hỏi riêng cho từng tầng thiết bị.
- tok/s và thời gian ra token đầu trên máy thật.
- Mức hao pin và nhiệt độ sau 10 phút.
- Tỷ lệ trả lời sai khi không có RAG.
