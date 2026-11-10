# Thiết kế SLM Việt Nam từ model có sẵn

Cập nhật: 2026-11-10 · Tác giả: Daipc

> Bản sống trên Claude Docs: https://claude.ai/artifact/Gg6cBaTDRQV6zmKh9BxN52

## Kết luận

SLM Việt Nam khả thi nhất hiện nay là **Qwen3.5-2B (hoặc Gemma 4 E2B) + LoRA tiếng Việt train trên MacBook bằng MLX + quant 4-bit chạy qua llama.cpp**, với một router nhỏ quyết định khi nào gọi model lớn qua tool. Không pretrain, không distill, không thuê GPU.

| Ràng buộc | Hệ quả kỹ thuật |
| --- | --- |
| Kế thừa kỹ thuật đang có | Base open-weight 2026 đã biết tiếng Việt; chỉ cần LoRA để chỉnh giọng và hành vi |
| Máy phổ thông | Model ≤ 2B tham số, file 4-bit ≤ 1.6 GB, context chạy thực tế 4–8K |
| Chat, search, note, dự đoán hằng ngày | 4 nhóm việc hẹp, model nhỏ làm tốt khi có RAG và template; dự đoán = hoàn thành câu và gợi ý bước tiếp, không phải dự báo số liệu |
| Việc chuyên môn gọi model lớn | SLM phải học thêm một kỹ năng: biết mình không đủ sức và gọi đúng tool `ask_expert` |
| Train trên máy cá nhân | MacBook Pro Apple Silicon → MLX-LM là đường chính; mỗi lần train 2B với 10–20k mẫu mất 1–3 giờ |

Phần phải tự làm, không mua được: **dữ liệu tiếng Việt cho 4 nhóm việc** và **dữ liệu dạy SLM biết lúc nào gọi model lớn**. Model và công cụ đều có sẵn.

## 1. Kỹ thuật đang có và kỹ thuật tương thích

Có 4 cách tạo SLM từ model có sẵn. Chỉ một cách thỏa cả 5 ràng buộc.

| Cách | Cần gì | Chạy trên MacBook? | Kết luận |
| --- | --- | --- | --- |
| Pretrain từ đầu (kiểu PhoGPT) | Hàng trăm GB dữ liệu Việt, cụm GPU nhiều tuần | Không | Loại |
| Distill từ model lớn | Teacher chạy liên tục, GPU nhiều ngày | Không | Loại cho v1 |
| Continued pretraining tiếng Việt (kiểu Vistral, URA-LLaMA) | Vài GB văn bản Việt, GPU vài ngày | Chỉ ở quy mô rất nhỏ | Không cần: base 2026 đã biết tiếng Việt |
| **LoRA/QLoRA trên base đa ngôn ngữ** | 10–30k mẫu hội thoại, 1 máy cá nhân, vài giờ | **Có** | **Chọn** |

Các model Việt mở trước đây (Vistral, PhoGPT, URA-LLaMA, GemSUra) đều phải continued-pretrain vì base thời 2023–2024 yếu tiếng Việt. Base 2026 khác: Qwen3.5 hỗ trợ 201 ngôn ngữ, Gemma 4 hỗ trợ 140+ ngôn ngữ. Phần tốn kém nhất (dạy tiếng Việt) đã có sẵn; còn lại là dạy hành vi.

**Stack tương thích:**

| Lớp | Chọn | Vì sao |
| --- | --- | --- |
| Base | Qwen3.5-2B (chính), Gemma 4 E2B (dự phòng) | Cùng cỡ ~2B, Apache 2.0, có tool calling. Qwen3.5-2B 4-bit chạy được iPhone 15 Pro trở lên |
| Train | MLX-LM `mlx_lm.lora` trên Mac | Đường nhanh nhất cho LoRA trên Apple Silicon. Lưu ý: Qwen3.5 có phần vision, phải strip weight vision trước khi train LoRA bằng MLX |
| Chuyển đổi | PEFT LoRA → GGUF bằng `convert_lora_to_gguf.py` | llama.cpp chuyển được mọi adapter PEFT sang GGUF và nạp cùng base GGUF |
| Runtime | llama.cpp (Mac, Windows, Android, iOS) | Adapter là file GGUF riêng, không merge vào base; hỗ trợ nhiều adapter và hot-swap |
| RAG | Embedding nhỏ đã quant + sqlite-vec | Chạy cùng SLM trong 4 GB RAM |
| Tool lớn | OpenAI-compatible API (Claude, GPT, hoặc Qwen 9B trên máy mạnh) | SLM gọi qua function call, user chọn nhà cung cấp |

Cần kiểm tra ngay tuần 1: llama.cpp hỗ trợ LoRA trên kiến trúc lai của Qwen3.5 (Gated DeltaNet) đầy đủ chưa. Nếu chưa thì chuyển sang Gemma 4 E2B.

## 2. Thiết bị phổ thông

Một base duy nhất cỡ 2B phủ được từ điện thoại 6 GB đến laptop. Máy 4 GB dùng bản 0.8B với cùng LoRA pipeline, chất lượng thấp hơn rõ nên chỉ làm sau khi bản 2B ổn.

| Tầng | Máy | Model 4-bit | File | Context thực tế | Tốc độ ước tính |
| --- | --- | --- | --- | --- | --- |
| T0 | Android 4 GB, laptop cũ 8 GB không GPU | Qwen3.5-0.8B / Gemma 4 E2B Q3 | 0.6–1.2 GB | 2K | 8–15 tok/s |
| T1 | Android 6–8 GB, iPhone 15 Pro+, laptop 8 GB | **Qwen3.5-2B Q4_K_M** | ~1.5 GB | 4–8K | 15–30 tok/s |
| T2 | Laptop 16 GB, Mac M-series | Qwen3.5-4B Q4 | ~2.6 GB | 8–16K | 25–50 tok/s |

Số tok/s là ước tính, cần đo trên máy thật. Thứ quyết định là **RAM trống**, không phải RAM danh nghĩa: Android 6 GB thường chỉ còn 2–3 GB cho app.

**Quy tắc trong app:**

- Khi cài: đo RAM trống, chọn tầng, tải đúng file. User không chọn model.
- Ngân sách RAM = model + KV cache + embedding (~100–300 MB) + app. Đặt trần context để không tràn.
- Cho phép user chọn "chỉ tải qua Wi-Fi" vì file 1–2 GB.
- Cùng một LoRA tiếng Việt không dùng chung được giữa 0.8B / 2B / 4B. Mỗi tầng train riêng, cùng dữ liệu.

## 3. Bốn nhóm việc hằng ngày

SLM 2B làm tốt khi mỗi việc được thu hẹp thành thao tác cụ thể và có dữ liệu địa phương hỗ trợ. Việc nào cần kiến thức rộng hoặc suy luận dài thì đẩy sang model lớn.

| Nhóm | SLM tự làm | SLM cần học (LoRA) | Đẩy sang model lớn |
| --- | --- | --- | --- |
| **Chat** | Hỏi đáp ngắn, soạn tin nhắn, dịch câu ngắn Việt–Anh, sửa chính tả, tóm tắt đoạn < 1 trang | Giọng Việt tự nhiên, xưng hô đúng (anh/chị/em/bạn), ngắn gọn, không lẫn tiếng Trung/Anh | Viết dài, lập luận, kiến thức chuyên ngành |
| **Search** | Tìm trong ghi chú, file, lịch sử chat của user (RAG local); tóm tắt kết quả web do app fetch về | Trả lời bám nguồn, trích đoạn, nói rõ khi không tìm thấy | Tổng hợp nhiều nguồn, câu hỏi thời sự |
| **Note** | Ghi nhanh → chuẩn hóa thành ghi chú có tiêu đề, tag, việc cần làm; trích ngày giờ thành lịch | Output JSON đúng schema; hiểu ngày giờ tiếng Việt ("thứ 6 tuần sau", "25 tết") | Không cần |
| **Dự đoán** | Gợi ý câu tiếp theo khi gõ, gợi ý trả lời nhanh cho tin nhắn, nhắc việc lặp lại theo thói quen | Hoàn thành câu tiếng Việt ngắn, đúng ngữ cảnh cá nhân (học từ lịch sử trên máy) | Dự báo số liệu, phân tích xu hướng |

Lưu ý về "dự đoán": model ngôn ngữ 2B dự đoán **chữ và hành động tiếp theo** tốt, không dự báo số liệu được. Nếu muốn dự báo chi tiêu hay doanh thu thì dùng code thống kê đơn giản trong app, SLM chỉ diễn giải kết quả.

**Dữ liệu train cho một LoRA chung** (mục tiêu 15–20k mẫu):

| Loại | Tỷ lệ | Nguồn |
| --- | --- | --- |
| Chat tiếng Việt đa chủ đề, nhiều xưng hô | 30% | Teacher sinh + lọc; một phần từ dataset Việt mở đã kiểm tra license |
| RAG: câu hỏi + đoạn ngữ cảnh → trả lời có trích, hoặc "không có" | 25% | Teacher sinh từ văn bản Việt thật (wiki, tin, ghi chú mẫu) |
| Note → JSON, trích ngày giờ | 15% | Sinh theo schema, kiểm tra tự động |
| Tool calling (`ask_expert`, `search_notes`, `create_event`) | 20% | Sinh theo schema, gồm cả mẫu **không** gọi tool |
| Hoàn thành câu, gợi ý trả lời nhanh | 5% | Cắt từ hội thoại Việt |
| An toàn, từ chối, chat chung | 5% | Giữ hành vi base |

## 4. Router: khi nào SLM tự xử, khi nào gọi model lớn

Router không phải một model riêng. Chính SLM quyết định bằng tool calling: nó được dạy gọi `ask_expert` khi việc vượt sức, và **không** gọi khi việc đơn giản.

```mermaid
flowchart TD
  subgraph Device["Trên máy user (offline)"]
    A[User gõ / nói] --> B[RAG cục bộ<br/>ghi chú, file, lịch sử]
    B --> C[SLM 2B + LoRA Việt<br/>sinh câu trả lời hoặc tool call]
    C --> D{SLM tự xử<br/>hay gọi tool?}
    D -- tự xử --> Z[Trả lời user]
    D -- tool local --> E[Tool local<br/>search_notes, create_event, lịch]
    D -- ask_expert --> F[Kiểm tra trước khi gửi<br/>đã opt-in? bỏ PII, chỉ gửi câu hỏi]
    F -- không mạng / không opt-in --> G[SLM trả lời ngắn + nói rõ giới hạn]
    G --> Z
    E --> Z
  end
  subgraph Cloud["Bên ngoài (opt-in)"]
    H[Model lớn<br/>API user chọn]
  end
  F -- có --> H
  H -- kết quả về, SLM diễn giải ngắn --> Z
```

Một lượt hội thoại chạy qua SLM một lần; nếu SLM trả về tool call thì app thực thi tool rồi đưa kết quả lại cho SLM diễn giải.

**Dạy SLM biết lúc nào gọi `ask_expert`.** Đây là phần khó nhất và là thứ làm SLM này khác model thường:

- Dữ liệu train có cặp: cùng một chủ đề, câu dễ → trả lời thẳng; câu khó → `ask_expert`. Ví dụ: "thuế VAT là gì" trả lời thẳng; "tính thuế cho hợp đồng này" gọi expert.
- Tiêu chí gọi expert ghi rõ trong system prompt: cần kiến thức chuyên môn (y, luật, tài chính, code), cần suy luận nhiều bước, cần viết > 300 từ, user nói "hỏi chuyên gia".
- Eval riêng: tỷ lệ gọi đúng (precision/recall) trên 200 câu gán nhãn. Mục tiêu: không bỏ sót câu khó > 90%, không gọi thừa > 80%.
- Lưới an toàn ngoài model: user luôn có nút "hỏi chuyên gia" để ép gọi, và có thể tắt hoàn toàn để chạy 100% offline.

**Model lớn là gì:** bất kỳ API OpenAI-compatible. Người dùng phổ thông dùng key của app (có hạn mức); người có máy mạnh trỏ về Qwen3.5-9B chạy local để vẫn offline hoàn toàn. SLM không cần biết phía sau là gì.

## 5. Training trên máy cá nhân

MacBook Pro Apple Silicon đủ để train LoRA cho model 2B. Bộ nhớ thống nhất là lợi thế: Mac 16 GB fine-tune được tại chỗ. Giới hạn là thời gian, không phải khả năng.

**Yêu cầu phần cứng:**

| Model train | RAM Mac tối thiểu | Cách | Ước tính 1 epoch, 15k mẫu, 2K token |
| --- | --- | --- | --- |
| Qwen3.5-0.8B | 8 GB | LoRA trên BF16 | 20–40 phút |
| **Qwen3.5-2B** | **16 GB** | LoRA trên BF16, hoặc QLoRA nếu mở context dài | 1–2 giờ |
| Qwen3.5-4B | 16 GB (QLoRA) / 32 GB | QLoRA trên bản 4-bit | 2–4 giờ |
| Gemma 4 E2B | 16 GB | QLoRA (5.1B tham số tổng do PLE) | 1.5–3 giờ |

Thời gian là ước tính cho M2/M3 Pro; đo lại trên máy thật ở lần chạy đầu. Nếu Mac 8 GB: chỉ train 0.8B, hoặc cắt mẫu về 1K token và batch 1.

**Quy trình một lần train:**

1. Chuẩn bị `train.jsonl` / `valid.jsonl` dạng `{"messages": [...]}` có cả tool call. Tách 5% làm valid, không trùng eval.
2. Tải base BF16 từ `mlx-community`. Với Qwen3.5 cần strip phần vision trước (xem mục 1).
3. `mlx_lm.lora --train`: rank 16, alpha 32, LR 1e-4 (sweep 5e-5 / 2e-4), 2 epoch, max_seq 2048, batch 2–4, LoRA trên mọi lớp linear. Chạy qua đêm, cắm sạc.
4. Eval trên BF16 bằng `mlx_lm.generate` + script chấm.
5. `mlx_lm.fuse` để xuất adapter định dạng PEFT, rồi `convert_lora_to_gguf.py` → `adapter.gguf`.
6. Quant base sang Q4_K_M bằng llama.cpp (hoặc tải GGUF có sẵn cùng version). Chạy `llama-cli -m base.gguf --lora adapter.gguf`, eval lại. Tụt > 2% thì thử Q5.
7. Giữ adapter PEFT gốc để train tiếp; giữ GGUF để ship.

**Dữ liệu tiếng Việt, làm trên máy cá nhân:**

- Sinh bằng teacher chạy local (Qwen3.5-9B trên chính Mac qua Ollama) hoặc API. Teacher open-weight tránh được vấn đề license output.
- Seed từ văn bản Việt thật (wiki, tin tức, ghi chú mẫu) để đa dạng chủ đề, không để teacher tự nghĩ.
- Lọc tự động: khử trùng, bỏ mẫu lẫn chữ Hán/tiếng Anh không chủ ý, JSON/tool call phải parse được, judge ≥ 4/5.
- Người duyệt 5% ngẫu nhiên, tập trung vào xưng hô và độ tự nhiên.
- Thời gian: sinh 20k mẫu bằng 9B local mất khoảng 1–2 ngày máy chạy nền.

**Eval cố định** (viết một lần): 200 câu chat Việt, 100 câu RAG, 100 note→JSON, 200 câu gán nhãn gọi/không gọi expert, 100 câu chung chống quên. Chấm bằng teacher 9B local + script, người chấm lại 10%.

## 6. Lộ trình và rủi ro

Làm theo 4 chặng, mỗi chặng có thứ chạy được. Chặng 1 quyết định base, đừng bỏ qua.

| Chặng | Thời gian | Làm gì | Kết quả |
| --- | --- | --- | --- |
| 1. Chứng minh stack | 3–4 ngày | Chạy Qwen3.5-2B và Gemma 4 E2B qua llama.cpp trên Mac + 1 Android. Train LoRA thử 500 mẫu bằng MLX, convert GGUF, nạp được. Viết bộ eval | Chốt base; pipeline train→convert→chạy thông suốt |
| 2. LoRA Việt v1 | 1–2 tuần | Sinh + lọc 15–20k mẫu, train 3 cấu hình LR, eval, quant | Adapter thắng base gốc trên eval Việt, không tụt eval chung |
| 3. Router + demo app | 1–2 tuần | Tích hợp llama.cpp, RAG local, tool `ask_expert`, 3 tool local. Test với 5 người | Demo offline trên Mac và 1 Android; số liệu gọi expert đúng/sai |
| 4. Mở rộng tầng | sau đó | Train cùng dữ liệu cho 0.8B (T0) và 4B (T2); cân nhắc LoRA theo nghề như plan 01 | 3 file cho 3 tầng máy |

**Rủi ro chính:**

| Rủi ro | Xử lý |
| --- | --- |
| llama.cpp chưa hỗ trợ LoRA cho kiến trúc lai Qwen3.5 trên mobile | Kiểm tra ngay chặng 1; dự phòng Gemma 4 E2B |
| Tiếng Việt của 2B vẫn lẫn chữ Hán hoặc dịch máy | Tăng mẫu chat, thêm mẫu âm (DPO) cho lỗi này; nếu không đủ thì T1 dùng 4B và chấp nhận bỏ máy 6 GB |
| SLM gọi expert quá nhiều hoặc quá ít | Eval riêng 200 câu; chỉnh tỷ lệ mẫu gọi/không gọi; nút ép gọi cho user |
| Train trên Mac chậm làm vòng lặp dài | Thử nhanh trên 0.8B và 500 mẫu trước; chỉ chạy 2B khi cấu hình đã ổn |
| Quant 4-bit làm mất hiệu quả LoRA | Eval trên GGUF, không chỉ trên BF16; thử Q5_K_M |
| Dữ liệu user gửi lên expert chứa thông tin riêng | Chỉ gửi câu hỏi đã lọc PII, không gửi ghi chú/RAG; opt-in rõ theo Luật BVDLCN 2025 |

**Việc cần chốt:**

- [ ] RAM của MacBook (16 hay 32 GB) để chốt có train 4B tại chỗ hay không
- [ ] Model lớn mặc định cho `ask_expert` (API nào, ai trả tiền)
- [ ] Android máy thật để test tầng T1
