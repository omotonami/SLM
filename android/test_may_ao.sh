#!/bin/bash
# Cài APK vào máy ảo, mở app, chụp màn hình, ghi log
mkdir -p ket_qua; cd ket_qua
{ adb shell getprop ro.product.cpu.abilist; adb shell getprop ro.build.version.release; adb install -r ../SLM-Viet.apk; } 2>&1 | tee cai.txt
grep -q Success cai.txt || exit 1
adb logcat -c; adb shell am start -W -n vn.slm/.Main 2>&1 | tee mo.txt; sleep 12
adb exec-out screencap -p > man_hinh.png; adb logcat -d > logcat.txt; grep -E 'FATAL EXCEPTION|AndroidRuntime|chromium.*(Error|error)' logcat.txt | head -20
adb shell pidof vn.slm || { echo "APP BỊ TẮT"; exit 1; }
