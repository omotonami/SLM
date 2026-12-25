#!/bin/bash
# Đọc kho kiến thức thật bằng app trên máy ảo
. android/kho.env; F=kho-${KBSHA:0:12}.db
[ -f kho.db ] || curl -sSfL --retry 9 --retry-delay 30 --retry-all-errors -o kho.db https://github.com/omotonami/SLM/releases/download/kho-${KBSHA:0:12}/kho_kien_thuc.db || exit 1
echo "$KBSHA  kho.db" | sha256sum -c || exit 1
adb root; sleep 4; adb wait-for-device; adb shell am force-stop vn.slm; P=/data/media/0/Android/data/vn.slm/files; adb push kho.db $P/$F | tail -1; U=$(adb shell stat -c %u /data/data/vn.slm | tr -d '\r'); adb shell "chown $U:1078 $P/$F; chmod 660 $P/$F; restorecon $P/$F; ls -la $P"
adb logcat -c; adb shell "am start -W -n vn.slm/.Main --es thu_kho '[\"kieu\",\"truyen kieu\",\"tac gia\"]'" | tail -2; sleep 10
adb logcat -d | grep -E ' slm |FATAL' | tee k.txt; adb exec-out uiautomator dump /dev/tty 2>/dev/null | grep -oE 'text="[^"]{3,}"' | head; grep -q 'KHO 120 doan' k.txt && echo "ĐỌC KHO: ĐẠT"
