# Review sơ đồ luồng app

Cập nhật: 2026-11-06

![Sơ đồ luồng app](assets/app-flow.png)

**Kết luận:** Kiến trúc đúng hướng: chọn nghề, base nhẹ 1–2 GB, LoRA theo nghề, RAG cục bộ. Vòng lặp học từ hành vi user (nửa phải sơ đồ) thiếu 3 khâu bắt buộc: consent, ẩn danh thật sự, và cổng eval trước khi phát hành.

## Điểm nên giữ

- **Chọn nghề ngay từ đầu**: tập tác vụ hẹp, model 2B + template xử lý được.
- **Base 1–2 GB** (Qwen3.5-2B hoặc Gemma 4 E2B, 4-bit): chạy được trên điện thoại tầm trung.
- **Adapter LoRA theo nghề**: vài chục MB, cập nhật nhẹ, không tải lại base.
- **RAG cục bộ**: bảng giá, giáo án… không rời máy.

## Vấn đề, theo mức nghiêm trọng

1. 🔴 **Thiếu consent trước khi gửi dữ liệu lên cloud.** Luật Bảo vệ dữ liệu cá nhân 2025 (hiệu lực 1/1/2026) và Nghị định 356/2025 siết yêu cầu đồng ý theo từng mục đích; Điều 30 riêng về AI và cloud. Cần opt-in riêng cho "cải thiện model", mặc định tắt. Cần pháp chế xác nhận.
2. 🔴 **Ẩn danh hoá trên máy yếu hơn sơ đồ thể hiện.** Model 2B không ẩn danh văn bản tự do đáng tin; bảng giá còn là bí mật kinh doanh. Chỉ gửi tín hiệu (template, chấp nhận/sửa/bỏ), không gửi nội dung RAG.
3. 🔴 **Thiếu eval gate giữa fine-tune và phát hành.** Cần bộ test cố định mỗi nghề, rollout theo đợt (5% trước), giữ adapter cũ để rollback.
4. 🟡 **"Hành vi" chưa phải dữ liệu train được.** Tín hiệu có giá trị là cặp (gợi ý AI → bản user sửa), dùng cho SFT/DPO.
5. 🟡 **Gom theo nghề, chống đầu độc.** Quyết định "đủ data" đặt ở cloud trên toàn nghề, có ngưỡng số user tối thiểu.
6. 🟡 **Adapter khoá vào phiên bản base.** Quản lý `base_version + adapter_version`; runtime mobile phải hỗ trợ nạp LoRA lúc chạy.
7. 🟢 **Ngân sách dung lượng chưa tính embedding** (100–600 MB). "Nhắc lịch" cần function calling.

## Vòng lặp đề xuất

```mermaid
flowchart TD
  A[AI gợi ý] --> B[User chấp nhận / sửa / bỏ]
  B --> C[Lưu cặp gợi ý - kết quả trên máy]
  C --> D{Đã opt-in?}
  D -- Không --> E[Chỉ dùng cục bộ]
  D -- Có --> F[Lọc PII, chỉ gửi tín hiệu<br/>không gửi tài liệu RAG]
  F --> G[Cloud: gom theo nghề]
  G --> H{Đủ N user?}
  H -- Chưa --> G
  H -- Đủ --> I[Fine-tune LoRA]
  I --> J{Eval gate:<br/>vượt bản cũ?}
  J -- Không --> K[Huỷ, giữ bản cũ]
  J -- Có --> L[Rollout 5% → 100%<br/>giữ bản cũ để rollback]
```
