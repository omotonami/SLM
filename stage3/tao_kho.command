#!/bin/bash
# Tải kho kiến thức đã tạo sẵn (khỏi phải tự tạo)
cd "$(dirname "$0")" && curl -fL -C - -o kho_kien_thuc.db.tmp https://github.com/omotonami/SLM/releases/download/kho-0664cb0c2695/kho_kien_thuc.db && mv kho_kien_thuc.db.tmp kho_kien_thuc.db && echo "Xong. Mở lại chay_slm.command."
