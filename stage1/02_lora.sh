#!/usr/bin/env bash
# Train LoRA thử bằng MLX -> fuse -> GGUF adapter -> nạp bằng llama.cpp.
# Lưu ý: Qwen3.5 là model đa phương thức; nếu mlx_lm báo lỗi vision weights, dùng bản text-only hoặc bỏ vision weights (xem docs/04).
set -e; source .venv/bin/activate
BASE_HF=${BASE_HF:-Qwen/Qwen3.5-2B}
python make_sample_data.py
mlx_lm.lora --model $BASE_HF --train --data data --iters 300 --batch-size 2 \
  --learning-rate 1e-4 --num-layers 16 --max-seq-length 1024 --adapter-path adapters/test 2>&1 | tee out/train.txt
mlx_lm.lora --model $BASE_HF --adapter-path adapters/test --data data --test 2>&1 | tee out/test.txt
# Adapter MLX -> PEFT format cần bước chuyển; thử script convert của llama.cpp:
python llama.cpp/convert_lora_to_gguf.py adapters/test --base $BASE_HF --outfile out/adapter-test.gguf 2>&1 | tee out/convert.txt || echo "CONVERT FAIL - ghi lại lỗi này, đây là rủi ro chính của chặng 1"
F=$(ls models/qwen35_2b/*.gguf | head -1)
llama-completion -m "$F" --lora out/adapter-test.gguf -p "Ghi chú: họp 9h thứ Sáu với anh Tú về demo" -n 100 -ngl 99 2>&1 | tee out/lora_run.txt
