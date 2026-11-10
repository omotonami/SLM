# Plan tạo SLM + LoRA theo nghề cho app AI local

Cập nhật: 2026-11-07 · Tác giả: Daipc

> Bản sống của tài liệu này nằm trên Claude Docs: https://claude.ai/artifact/RR84ysoYcoPkCktfvVt265

## Bản nén 2 tuần (MVP)

Trong 10 ngày làm việc, mục tiêu là một bản demo chạy offline cho **1 nghề**, có số liệu eval và phản hồi của người làm nghề thật để quyết định có làm tiếp kế hoạch đầy đủ bên dưới hay không. App thật, beta và vòng lặp dữ liệu user chưa làm.

**Cắt gọn so với kế hoạch đầy đủ:**

| Kế hoạch đầy đủ | Bản 2 tuần |
| --- | --- |
| 3 nghề pilot | 1 nghề |
| LoRA chung (merge) + LoRA nghề riêng | **Một LoRA duy nhất** gộp cả 4 tác vụ + dữ liệu nghề; tách lớp sau |
| 15–30k mẫu | 8–10k mẫu, mỗi tác vụ ≥ 2.000 |
| So sánh kỹ 2 base | Test nhanh 1 ngày trên máy thật rồi chốt |
| Bộ eval 450 prompt | 100 prompt nghề + 50 prompt chung |
| App + CDN + beta 50–200 user | Demo (Android hoặc Mac) + 3–5 người làm nghề dùng thử |
| Vòng lặp dữ liệu user, consent | Chưa làm; chỉ ghi chấp nhận/sửa/bỏ trong buổi test |

**Lịch 10 ngày:**

1. **N1 — Chốt phạm vi.** Chọn nghề, viết JSON schema checklist và định nghĩa tool nhắc lịch. Cùng người làm nghề viết 150 prompt eval.
2. **N2 — Chốt base.** Chạy Qwen3.5-2B và Gemma 4 E2B bằng llama.cpp trên Mac + 1 Android: đo tok/s, RAM, test nạp LoRA. Chốt base, chạy eval baseline.
3. **N3 — Sinh dữ liệu.** Dùng teacher sinh 10–12k mẫu thô, seed từ mẫu thật của người làm nghề.
4. **N4 — Lọc dữ liệu.** Khử trùng, bỏ JSON/tool call lỗi, judge ≥ 4/5, người làm nghề duyệt 5%. Chốt 8–10k mẫu. **Đêm N4:** train 3 mức LR (5e-5 / 1e-4 / 2e-4) trên máy cá nhân.
5. **N5 — Chọn model.** Eval 3 bản trên BF16, chọn bản tốt nhất. Quant base Q4_K_M, chuyển adapter sang GGUF, eval lại.
6. **N6 — Demo, phần lõi.** llama.cpp + base + LoRA trong app demo; constrained decoding cho JSON.
7. **N7 — Demo, RAG và tool.** Embedding nhỏ + index local (ví dụ sqlite-vec); tool call nhắc lịch; ghi log chấp nhận/sửa/bỏ.
8. **N8 — Test với người thật.** 3–5 người làm nghề dùng trên tài liệu của họ, mỗi người 30–45 phút.
9. **N9 — Sửa.** Lấy các bản user đã sửa bổ sung vào dữ liệu, train lại đúng một vòng nếu cần.
10. **N10 — Go/no-go.** Báo cáo: điểm eval so với baseline, tok/s và RAM trên máy thật, tỷ lệ gợi ý được chấp nhận hoặc chỉ sửa nhẹ.

**Điều kiện để kịp 2 tuần** (thiếu một điều là trễ):

- [ ] Có sẵn 1 người làm nghề vào N1, N4, N8
- [ ] Teacher model và key/máy chạy teacher sẵn sàng từ N1
- [ ] llama.cpp chạy được base đã chọn và nạp được LoRA ngay N2; nếu không, đổi base ngay trong ngày

**Tiêu chí go:** thắng base gốc ≥ 60% trên eval nghề, eval chung không tụt quá 2%, JSON/tool call đúng ≥ 95%, và ≥ 60% gợi ý được chấp nhận hoặc chỉ sửa nhẹ trong buổi test. Đạt thì chạy tiếp kế hoạch đầy đủ bên dưới, bắt đầu từ việc tách LoRA chung và thêm 2 nghề.

## Mục tiêu và phạm vi v1

Sau khoảng 12 tuần, app có một SLM chạy offline trên máy 4 GB RAM trở lên, kèm adapter LoRA cho 3 nghề pilot. Từ tháng thứ 4, vòng lặp dữ liệu từ user bắt đầu cải thiện adapter hằng tháng.

**Không tự pretrain hay distill.** "SLM của app" được tạo bằng cách fine-tune trên một model open-weight có sẵn:

1. **Base**: model open-weight cỡ khoảng 2B, quant 4-bit, file 1–2 GB.
2. **LoRA chung** (merge vào base): giọng văn tiếng Việt, định dạng output của app, cách gọi tool, cách trả lời bám tài liệu RAG.
3. **LoRA nghề** (nạp lúc chạy, vài chục MB): thuật ngữ, mẫu tin nhắn, checklist đặc thù từng nghề.

**Tác vụ v1** (lấy từ sơ đồ app):

| Tác vụ | Output | Kỹ thuật |
| --- | --- | --- |
| Soạn tin nhắn | Văn bản, nhiều giọng (lịch sự / thân mật) | SFT |
| Tạo checklist | JSON theo schema của app | SFT + constrained decoding |
| Nhắc lịch | Function call vào lịch hệ điều hành | SFT tool-calling |
| Hỏi đáp tài liệu riêng | Câu trả lời + trích nguồn, hoặc "không có trong tài liệu" | RAG + SFT grounding |

**Nghề pilot** (đề xuất, cần chốt): bán hàng / tiệm nhỏ (bảng giá), giáo viên (giáo án), kỹ thuật / an toàn lao động (quy trình an toàn).

## Kiến trúc model

App chỉ ship một file base, còn mỗi nghề là một adapter nhỏ nạp chồng lên.

```mermaid
flowchart LR
  subgraph Cloud["Cloud / máy train"]
    A["Model open-weight ~2B<br/>BF16, chưa quant"] --> B["Fine-tune LoRA chung<br/>rồi merge vào base"]
    B --> C["Quant 4-bit (GGUF)<br/>kiểm tra lại eval sau quant"]
    B --> D["Fine-tune LoRA từng nghề<br/>train trên base đã merge (BF16)"]
  end
  subgraph Device["Trên máy user"]
    E["SLM base của app<br/>4-bit, 1–2 GB, tải một lần"]
    F["LoRA nghề<br/>gắn lên base lúc chạy,<br/>cập nhật không tải lại base"]
    G["RAG cục bộ<br/>embedding nhỏ + index,<br/>tài liệu không rời máy"]
  end
  C --> E
  D --> F
```

LoRA chung được merge hẳn vào base để app không phải nạp hai adapter cùng lúc. LoRA nghề train trên bản BF16 đã merge, sau đó chạy trên bản 4-bit, nên phải eval lại trên bản quant.

**Quy tắc version:**

- Mỗi adapter gắn cứng với một `base_version`. App chỉ tải adapter có `base_version` khớp với base đang cài.
- Manifest trên CDN: `base_version`, danh sách `{nghe, adapter_version, checksum, min_app_version}`.
- Khi đổi base (ví dụ lên thế hệ model mới), mọi adapter phải train lại. Vì vậy **tài sản thật là bộ dữ liệu train và bộ eval**, không phải file adapter.

## Phase 0 — Chọn base và dựng bộ eval (tuần 1–2)

Kết quả của phase: chốt một base model, đóng băng version, và có bộ eval dùng cho mọi phase sau.

**Ứng viên base** (cùng cỡ ~2B, Apache 2.0):

| Model | Điểm mạnh | Cần kiểm tra |
| --- | --- | --- |
| Qwen3.5-2B | Đa ngôn ngữ rộng, cùng họ với 4B/9B để nâng cấp sau | Kiến trúc lai (Gated DeltaNet): runtime mobile có hỗ trợ đủ và hỗ trợ nạp LoRA không |
| Gemma 4 E2B | Thiết kế cho mobile, có function calling và audio | File lớn hơn số tham số hiệu dụng do Per-Layer Embeddings; train LoRA trên kiến trúc này |

v1 chỉ chọn **một** base. Hai base nhân đôi số adapter phải train và eval. Base cỡ 4B cho máy mạnh để sang v2.

**Bộ eval** (làm một lần, dùng mãi):

- 100 prompt mỗi nghề × 3 nghề, chia đều 4 tác vụ. Người làm nghề thật viết hoặc duyệt.
- 150 prompt chung (hỏi đáp, viết, an toàn) để bắt lỗi quên kiến thức sau fine-tune.
- Chấm: LLM-as-judge cho toàn bộ, người chấm lại mẫu 10% để hiệu chỉnh judge. JSON và tool call chấm tự động (parse được, đúng tham số).
- Chỉ số thiết bị đo trên 3 máy thật (Android 4 GB, Android 8 GB, iPhone): tok/s, thời gian ra token đầu, RAM đỉnh, % pin và nhiệt độ sau 10 phút.

**Kiểm tra runtime:**

- [ ] llama.cpp build cho iOS và Android chạy được base đã chọn
- [ ] Nạp và đổi LoRA lúc chạy không cần load lại base
- [ ] So sánh Q4_K_M với Q5_K_M trên bộ eval
- [ ] Constrained decoding (grammar/JSON schema) chạy được trên mobile

## Phase 1 — Tạo SLM base của app bằng LoRA chung (tuần 3–5)

Kết quả: file `slm-base-v1` (4-bit), thắng base gốc trên cả 4 tác vụ mà không tụt điểm trên bộ eval chung.

**Dữ liệu: 15–30 nghìn mẫu tiếng Việt**, sinh bằng model teacher lớn rồi lọc:

| Loại mẫu | Tỷ lệ | Mục đích |
| --- | --- | --- |
| Soạn tin nhắn nhiều giọng | 30% | Giọng văn tự nhiên, ngắn gọn |
| Checklist JSON | 20% | Đúng schema của app |
| Tool call (nhắc lịch, tìm tài liệu) | 20% | Đúng tên hàm, đúng tham số, ngày giờ tiếng Việt |
| Hỏi đáp có context RAG | 25% | Trích nguồn; nói "không có trong tài liệu" khi đúng là không có |
| Chat chung, từ chối an toàn | 5% | Giữ hành vi gốc |

- Teacher: chọn model có **license cho phép dùng output để train model khác**. Model open-weight lớn là lựa chọn an toàn nhất; điều khoản của API thương mại cần đọc kỹ.
- Lọc: khử trùng lặp, bỏ mẫu JSON/tool call lỗi, judge chấm ≥ 4/5, người duyệt ngẫu nhiên 5%.
- **Không dùng mẫu nào trùng với bộ eval.**

Mỗi tác vụ tối thiểu 3.000 mẫu sạch. Chốt tổng số bằng learning curve: train trên 25% / 50% / 100% dữ liệu; nếu điểm eval vẫn tăng rõ ở mức 100% thì sinh thêm, hướng tới 30–40 nghìn.

**Cấu hình train khởi điểm** (tinh chỉnh theo eval):

| Tham số | Giá trị |
| --- | --- |
| Phương pháp | LoRA trên base BF16 (QLoRA nếu thiếu VRAM) |
| Rank / alpha | 16–32 / 2×rank |
| Target | Mọi lớp linear (attention + MLP) |
| Learning rate | Bắt đầu 1e-4; sweep 5e-5 / 1e-4 / 2e-4, chọn theo eval chung + eval tác vụ; cosine, warmup 3% |
| Epoch | 2–3 |
| Độ dài chuỗi | 2048–4096 |
| Công cụ | MLX-LM (Mac) hoặc Unsloth (PC NVIDIA); TRL/Axolotl khi chạy trên GPU thuê |
| Phần cứng | Máy cá nhân trước: Mac 16 GB (MLX-LM) hoặc PC GPU 8–12 GB (Unsloth QLoRA). Gemma 4 E2B nặng hơn (5.1B tham số tổng) nên dùng QLoRA. Chỉ thuê GPU theo giờ khi máy không chạy nổi hoặc cần sweep nhiều cấu hình song song |

**Quy trình xuất:**

1. Train LoRA chung → eval trên BF16.
2. Lưu riêng adapter LoRA chung (chưa merge) để train tiếp hoặc so sánh về sau. Sau đó merge vào base → lưu bản BF16 đã merge (dùng để train LoRA nghề).
3. Quant 4-bit → eval lại. Chỉ nhận nếu điểm tụt ≤ 2% so với BF16.
4. Đóng băng thành `base_version = 1`.

## Phase 2 — LoRA theo nghề, giai đoạn chưa có user (tuần 6–8)

Kết quả: 3 adapter, mỗi adapter thắng `slm-base-v1` trên bộ eval nghề của mình. Dữ liệu lấy từ người làm nghề thật cộng với dữ liệu sinh tự động, vì chưa có user.

**Với mỗi nghề:**

1. Thu từ 3–5 người làm nghề: 30–50 tin nhắn/checklist thật (đã xoá thông tin cá nhân), bảng thuật ngữ, 10 tình huống hay gặp.
2. Dùng teacher mở rộng từ các mẫu gốc thành 2–5 nghìn mẫu. Thêm 10–20% mẫu chung để chống quên.
3. Người làm nghề duyệt ngẫu nhiên 5–10%.
4. Train LoRA trên base BF16 đã merge: rank 8–16, 2–3 epoch. File adapter cỡ vài chục MB.
5. Chuyển adapter sang định dạng runtime (GGUF LoRA), eval trên base 4-bit.

**Cổng phát hành adapter** (áp dụng cho mọi lần sau, kể cả Phase 4):

| Tiêu chí | Ngưỡng đề xuất |
| --- | --- |
| Win rate trên eval nghề so với bản đang chạy | ≥ 55% |
| Điểm eval chung | Không tụt quá 2% |
| JSON parse được / tool call đúng | ≥ 98% / ≥ 95% |
| Tỷ lệ bịa khi RAG không có câu trả lời | Không tăng |

Các ngưỡng là điểm khởi đầu. Chốt lại sau khi có số liệu Phase 0.

## Phase 3 — Tích hợp vào app và beta (tuần 9–12)

Kết quả: 50–200 user beta mỗi nghề dùng app thật; có số liệu tỷ lệ chấp nhận gợi ý.

- [ ] **Phân phối model:** tải base khi mở app lần đầu qua CDN, có resume, kiểm checksum, chỉ tải qua Wi-Fi nếu user chọn.
- [ ] **Kiểm tra máy:** đo RAM trống trước khi tải; máy dưới ngưỡng thì báo rõ thay vì crash.
- [ ] **Adapter:** tải adapter của nghề đã chọn; giữ bản trước trên máy để rollback.
- [ ] **RAG:** model embedding nhỏ (đã quant) + index local; cộng dung lượng này vào ngân sách 1–2 GB.
- [ ] **Ghi phản hồi trên máy:** mỗi gợi ý lưu `{template_id, nghe, goi_y, hanh_dong: chap_nhan | sua | bo, ban_da_sua}`.
- [ ] **Màn hình đồng ý riêng** cho mục đích "dùng dữ liệu để cải thiện model", mặc định tắt, rút lại được bất cứ lúc nào.
- [ ] **Telemetry không chứa nội dung:** tok/s, lỗi, crash, tỷ lệ chấp nhận theo tác vụ.

Chỉ số chính để theo dõi: **tỷ lệ gợi ý được chấp nhận hoặc chỉ sửa nhẹ**, tách theo nghề và theo tác vụ.

## Phase 4 — Vòng lặp từ dữ liệu user (từ tháng 4, chu kỳ hằng tháng)

Adapter mới chỉ được học từ user đã đồng ý, chỉ từ tín hiệu gợi ý/sửa, và chỉ ra mắt khi qua cổng eval của Phase 2.

**Biến phản hồi thành dữ liệu train:**

| User làm gì | Thành dữ liệu gì |
| --- | --- |
| Chấp nhận nguyên | Mẫu SFT dương (trọng số thấp, tránh model tự củng cố thói quen cũ) |
| Sửa rồi dùng | Mẫu SFT với bản đã sửa làm đáp án; cặp DPO (bản sửa > gợi ý gốc) |
| Bỏ | Tín hiệu âm; chỉ dùng khi có mẫu tốt cùng prompt để ghép cặp DPO |

**Luồng mỗi chu kỳ:**

1. Trên máy: chỉ user đã opt-in mới gửi. Xoá số điện thoại, email, số giấy tờ, tên riêng bằng regex + NER. **Không bao giờ gửi tài liệu RAG hoặc đoạn trích từ tài liệu.**
2. Trên server: lọc PII lần hai, khử trùng, giới hạn số mẫu mỗi user (ví dụ ≤ 50/chu kỳ) để một người không làm lệch cả nghề.
3. Gom theo nghề. Chỉ train khi đủ ngưỡng, ví dụ ≥ 50 user khác nhau và ≥ 2.000 mẫu mới.
4. Train lại từ **toàn bộ dữ liệu tích luỹ** (dữ liệu Phase 2 + dữ liệu user), không train chồng lên adapter cũ.
5. Qua cổng phát hành. Trượt thì huỷ, giữ bản cũ.
6. Rollout 5% → 25% → 100%, mỗi bước theo dõi tỷ lệ chấp nhận 3–7 ngày. Tụt thì rollback.

**Pháp lý:** Luật Bảo vệ dữ liệu cá nhân 2025 có hiệu lực từ 1/1/2026, yêu cầu đồng ý theo từng mục đích. Cần thêm: chính sách lưu trữ (xoá dữ liệu thô sau khi train), xử lý yêu cầu xoá của user, và thủ tục riêng nếu server đặt ngoài Việt Nam. Phần này cần người làm pháp chế xác nhận ([nguồn](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/nghi-dinh-so-356-2025-nd-cp-quy-dinh-chi-tiet-mot-so-dieu-va-bien-phap-thi-hanh-luat-bao-ve-du-lieu-ca-nhan)).

## Nhân sự, chi phí, rủi ro, quyết định cần chốt

Tiền GPU không phải phần tốn nhất. Tốn nhất là công làm dữ liệu với người làm nghề và kiểm thử trên máy thật.

**Nhân sự tối thiểu:** 1 ML engineer (data + train + eval), 1 mobile engineer (runtime, tải model, RAG), 1 QA/data (duyệt mẫu, chấm eval), 3–5 người làm nghề mỗi nghề (bán thời gian, Phase 0–2).

**Chi phí tính toán** (ước tính, cần báo giá thật): mỗi lần train LoRA cho model ~2B với 15–30 nghìn mẫu chạy được trên máy cá nhân (Mac 16 GB hoặc GPU 8–12 GB), chậm hơn GPU thuê nhưng gần như không tốn tiền; chỉ thuê GPU theo giờ cho các đợt sweep. Cả v1 cần khoảng vài chục lần train thử. Chi phí sinh dữ liệu bằng teacher phụ thuộc model và cách chạy (API hay tự host).

**Rủi ro chính:**

| Rủi ro | Dấu hiệu | Cách xử lý |
| --- | --- | --- |
| Runtime mobile chưa hỗ trợ tốt base đã chọn hoặc nạp LoRA | Phase 0 test trên máy thật fail | Đổi sang ứng viên còn lại trước khi làm Phase 1 |
| Tiếng Việt của model 2B chưa đủ tự nhiên | Judge và người chấm < 3.5/5 | Tăng dữ liệu LoRA chung; nếu vẫn thiếu, đẩy base 4B lên sớm cho máy mạnh |
| Quên kiến thức sau fine-tune | Điểm eval chung tụt | Trộn mẫu chung, giảm rank hoặc epoch |
| Quant 4-bit làm hỏng hiệu quả LoRA | Eval trên 4-bit tụt > 2% so với BF16 | Thử Q5, hoặc train có tính đến quant |
| License output của teacher | Điều khoản cấm train model khác | Chỉ dùng teacher open-weight có license cho phép |
| Dữ liệu user bị đầu độc hoặc lệch | Một nhóm nhỏ chiếm phần lớn mẫu | Giới hạn mẫu/user, ngưỡng số user, cổng eval |

**Quyết định cần chốt trước tuần 1:**

- [ ] 3 nghề pilot nào, và ai là người làm nghề hỗ trợ
- [ ] Teacher model nào để sinh dữ liệu
- [ ] Server train và lưu dữ liệu đặt ở đâu (trong hay ngoài Việt Nam)
- [ ] Máy tối thiểu app cam kết hỗ trợ (4 GB hay 6 GB RAM)
