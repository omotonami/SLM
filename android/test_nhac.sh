#!/bin/bash
# Ghi 3 ghi chú vào app, kiểm tra thông báo hiện đúng giờ
set -x; adb root; sleep 4; adb wait-for-device; adb shell pm disable-user --user 0 com.google.android.gms; sleep 10; adb install -r SLM-Viet.apk || exit 1
adb shell pm grant vn.slm android.permission.POST_NOTIFICATIONS 2>/dev/null
adb shell am start -W -n vn.slm/.Main >/dev/null; sleep 6; adb shell am force-stop vn.slm; timeout 60 adb shell am wait-for-broadcast-idle | tail -1; sleep 5
F=/data/data/vn.slm/files; read D T < <(adb shell "date -d @\$((\$(date +%s)+130)) '+%Y-%m-%d %H:%M'" | tr -d '\r'); C=$(adb shell date +%Y-%m-%dT%H:%M:%S | tr -d '\r')
echo '[{"id":1,"created":"'$C'","done":false,"type":"reminder","title":"DON CON","time":"'$T'","date_text":null,"date":null,"raw":"x"},{"id":2,"created":"'$C'","done":true,"type":"reminder","title":"DA XONG","time":"'$T'","date_text":"nay","date":"'$D'","raw":"x"},{"id":3,"created":"'$C'","done":false,"type":"event","title":"HOP MAI","time":"9:00","date_text":"x","date":"2099-01-02","raw":"x"}]' > n.json
adb push n.json $F/notes.json; U=$(adb shell stat -c %u $F | tr -d '\r'); adb shell chown $U:$U $F/notes.json; adb shell restorecon $F/notes.json
adb shell am start -W -n vn.slm/.Main >/dev/null; sleep 8; adb shell cat $F/notes.json; echo; adb shell input keyevent 3; adb shell am kill vn.slm
adb shell dumpsys alarm | grep -B2 -A3 'nhac\.' | head -40; adb logcat -d | grep -E ' slm +:|(Killing|died|Force stopping|Start proc).*vn.slm' | tail; S1=$(adb shell pidof system_server); adb shell date; sleep 150; adb shell date; S2=$(adb shell pidof system_server); echo "KIEM system_server truoc=$S1 sau=$S2"
adb logcat -d | grep -E ' slm +:|vn\.slm' | grep -E ' slm +:|Killing|Force stopping' | tail -12 | cut -c1-230 | sed 's/^/KIEM /'
adb shell dumpsys alarm > al.txt; wc -l al.txt | sed 's/^/KIEM /'; grep -n -iE 'removal history|vn\.slm|10192|u0a192' al.txt | head -40 | cut -c1-230 | sed 's/^/KIEM /'
adb shell dumpsys notification --noredact | wc -l | sed 's/^/KIEM thongbao dong /'; adb shell dumpsys package vn.slm | grep -E 'EXACT|POST_NOTI|stopped=' | sed 's/^/KIEM /'
adb shell dumpsys notification --noredact | grep -E 'pkg=vn.slm|android.title=|android.text=' | grep -A2 vn.slm | tee n.txt
adb shell dumpsys alarm | grep -B1 -A2 'nhac\.' | tail -12; adb logcat -d | grep -E 'FATAL|AndroidRuntime.*vn.slm|E slm|(Killing|died|Force stopping).*vn.slm' | head -20
grep -q 'DON CON' n.txt && ! grep -q 'DA XONG\|HOP MAI' n.txt && echo "NHẮC VIỆC: ĐẠT"
