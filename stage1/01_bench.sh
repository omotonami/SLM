#!/usr/bin/env bash
# Tải GGUF Q4_K_M và đo tốc độ/RAM. Tương thích bash 3.2 của macOS.
# Sửa REPO/FILE nếu tên trên HuggingFace khác.
source .venv/bin/activate
mkdir -p out models
run() {
  k=$1; repo=$2; f=$3
  echo "=== $k ===" | tee -a out/bench.txt
  hf download "$repo" "$f" --local-dir models/$k 2>&1 | tail -2 || huggingface-cli download "$repo" "$f" --local-dir models/$k
  [ -f models/$k/$f ] || { echo "TẢI LỖI: $repo $f" | tee -a out/bench.txt; return; }
  llama-bench -m models/$k/$f -p 512 -n 128 -ngl 99 2>&1 | tee -a out/bench.txt
  /usr/bin/time -l llama-completion -m models/$k/$f -p "Viết ghi chú: họp 3h chiều mai với anh Nam về báo giá." -n 128 -ngl 99 2>&1 | grep -E "maximum resident|eval time" | tee -a out/bench.txt
}
run qwen35_2b unsloth/Qwen3.5-2B-GGUF Qwen3.5-2B-Q4_K_M.gguf
run gemma4_e2b unsloth/gemma-4-E2B-it-GGUF gemma-4-E2B-it-Q4_K_M.gguf
