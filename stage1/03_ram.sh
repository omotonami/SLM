#!/usr/bin/env bash
cd "$(dirname "$0")"
/usr/bin/time -l llama-completion -m models/qwen35_2b/Qwen3.5-2B-Q4_K_M.gguf -p "Xin chao" -n 64 -ngl 99 2>&1 | grep "maximum resident" | tee -a out/bench.txt
