#!/usr/bin/env bash
# Chặng 1 - cài môi trường (Mac Apple Silicon)
set -e
sysctl -n hw.memsize | awk '{printf "RAM: %.0f GB\n",$1/1073741824}'
command -v brew >/dev/null || { echo "Cần Homebrew: https://brew.sh"; exit 1; }
brew install llama.cpp cmake git || true
python3 -m venv .venv && source .venv/bin/activate
pip install -U mlx-lm "huggingface_hub[cli]" gguf transformers sentencepiece
[ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
mkdir -p models data adapters out
echo "OK. Tiếp: ./01_bench.sh"
