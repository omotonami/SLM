# Chặng 1 - chạy trong Terminal Mac
cd ~/Documents/SLM/stage1
./00_setup.sh   # cài môi trường
./01_bench.sh   # đo tốc độ + RAM của Qwen3.5-2B và Gemma 4 E2B (kết quả: out/bench.txt)
./02_lora.sh    # train LoRA 500 mẫu, convert GGUF, nạp thử (log: out/*.txt)
Gửi lại cho Claude nội dung thư mục out/ để chốt base. Nếu tên repo GGUF trên HuggingFace khác, sửa trong 01_bench.sh.
