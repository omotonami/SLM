#!/bin/bash
# Thử trọn vẹn: cài app, đưa model thật vào, chờ "Sẵn sàng", nhắn 2 câu, đọc chữ trên màn hình
chu() { adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb shell cat /sdcard/u.xml | python3 -c "
import sys,re,html
s=sys.stdin.read()
for t in re.findall(r' text=\"([^\"]+)\"',s): print('  |',html.unescape(t).replace(chr(10),' / ')[:300])"; }
adb install -r SLM-Viet.apk || exit 1
adb shell am start -W -n vn.slm/.Main >/dev/null; sleep 10; echo "--- màn hình đầu"; chu
D=/sdcard/Android/data/vn.slm/files; adb shell am force-stop vn.slm; adb push model.gguf $D/model.gguf | tail -1; adb shell ls -la $D
adb logcat -c; adb shell am start -W -n vn.slm/.Main >/dev/null
for i in $(seq 40); do sleep 15; T=$(chu); echo "$T" | grep -qE 'Sẵn sàng sau|Không chạy được' && break; done; echo "--- sau khi nạp"; echo "$T"
adb shell ps -A | grep -i slm; adb shell run-as vn.slm true 2>/dev/null
gui() { XY=$(adb shell cat /sdcard/u.xml | python3 -c "
import sys,re
n=[m for m in re.findall(r'<node [^>]+>',sys.stdin.read()) if 'EditText' in m][0]; a,b,c,d=map(int,re.search(r'bounds=\"\[(\d+),(\d+)\]\[(\d+),(\d+)\]',n).groups()); print((a+c)//2,(b+d)//2)")
 adb shell input tap $XY; sleep 2; adb shell input text "$1"; sleep 1; adb shell input keyevent 66; for i in $(seq 20); do sleep 12; T=$(chu); echo "$T" | grep -q 'Đang nghĩ' || break; done; echo "--- sau khi nhắn: $1"; echo "$T"; }
gui 'mai%s9h%shop%svoi%skhach'; adb shell input keyevent 4; sleep 2; chu >/dev/null; gui 'chao%sban'
adb logcat -d | grep -E 'FATAL|lowmemory|lmkd.*vn.slm' | head -5; echo "$T" | grep -q 'Lỗi' && exit 1; exit 0
