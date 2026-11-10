# SLM — AI chạy offline trên thiết bị local

Mục tiêu: tạo SLM (small language model) chạy hoàn toàn trên máy người dùng (điện thoại, laptop), phổ cập AI cho người làm nghề, đáp ứng vừa đủ nhu cầu hằng ngày mà không cần cloud.

## Hướng tiếp cận

- **Không tự pretrain hay distill.** Dùng model open-weight cỡ ~2B (Qwen3.5-2B hoặc Gemma 4 E2B), quant 4-bit.
- **LoRA chung** (merge vào base): giọng văn tiếng Việt, định dạng output, tool call, trả lời bám tài liệu RAG.
- **LoRA theo nghề** (nạp lúc chạy, vài chục MB): thuật ngữ, mẫu tin nhắn, checklist đặc thù từng nghề.
- **RAG cục bộ**: tài liệu riêng của user không rời máy.
- **Vòng lặp cải thiện**: chỉ học từ user đã opt-in, chỉ từ tín hiệu gợi ý/sửa, qua cổng eval trước khi phát hành.

## Tài liệu

| File | Nội dung |
| --- | --- |
| [docs/01-plan-slm-lora.md](docs/01-plan-slm-lora.md) | Plan tạo SLM + LoRA theo nghề (bản nén 2 tuần + kế hoạch đầy đủ) |
| [docs/02-model-feasibility.md](docs/02-model-feasibility.md) | Đánh giá khả thi: chọn model, phân tầng thiết bị, rủi ro |
| [docs/03-app-flow-review.md](docs/03-app-flow-review.md) | Review sơ đồ luồng app và vòng lặp dữ liệu user |
| [docs/04-slm-vietnam-design.md](docs/04-slm-vietnam-design.md) | Thiết kế SLM Việt Nam: stack, phân tầng máy, 4 nhóm việc, router gọi model lớn, train trên Mac |

Bản sống (chỉnh sửa, comment) của plan: Claude Docs — [Plan tạo SLM + LoRA theo nghề](https://claude.ai/artifact/RR84ysoYcoPkCktfvVt265).

## Trạng thái

- [ ] Chốt nghề pilot, teacher model, nơi đặt server, máy tối thiểu
- [ ] Sprint MVP 2 tuần (xem docs/01)
