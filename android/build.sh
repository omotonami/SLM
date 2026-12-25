#!/bin/bash
# Dựng APK trên Ubuntu: apt install aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk-headless binutils-aarch64-linux-gnu binutils-arm-linux-gnueabihf patchelf
set -e; cd "$(dirname "$0")"; V=b12110; W=${WORK:-/tmp/slmapk}; J=/usr/lib/android-sdk/platforms/android-23/android.jar
python3 gen_js.py; python3 test_giong.py; node test_web.js; node test_cau.js; mkdir -p "$W"; [ -d "$W/llama-$V" ] || curl -sL https://github.com/ggml-org/llama.cpp/releases/download/$V/llama-$V-bin-android-arm64.tar.gz | tar xz -C "$W"
rm -rf "$W/o"; mkdir -p "$W/o/lib/arm64-v8a" "$W/o/c"; L="$W/llama-$V"; O="$W/o/lib/arm64-v8a"
cp $L/libllama-server-impl.so $L/libllama-common.so $L/libllama.so $L/libmtmd.so $L/libggml.so $L/libggml-base.so $L/libggml-cpu-*.so $O/; cp $L/llama-server $O/libslmserver.so; aarch64-linux-gnu-strip $O/*.so
# Tự tìm thư viện cạnh file chạy, không phụ thuộc LD_LIBRARY_PATH
patchelf --page-size 16384 --set-rpath '$ORIGIN' $O/libslmserver.so; readelf -d $O/libslmserver.so | grep -i runpath
# Thư viện rỗng cho máy 32-bit: để app cài được và tự báo lý do, thay vì "Ứng dụng chưa được cài đặt"
mkdir -p "$W/o/lib/armeabi-v7a"; echo '.globl slm32; slm32: bx lr' | arm-linux-gnueabihf-as -o "$W/o/s.o" -; arm-linux-gnueabihf-ld -shared -o "$W/o/lib/armeabi-v7a/libslm32.so" "$W/o/s.o"
mkdir -p "$W/o/g"; . ./kho.env; mkdir -p "$W/o/src/vn/slm" "$W/o/assets"; cp assets/* "$W/o/assets/"; cp src/vn/slm/*.java "$W/o/src/vn/slm/"
sed -i "s/@KBSHA@/$KBSHA/g;s/@KBSIZE@/$KBSIZE/g;s/@KBTAG@/${KBSHA:0:12}/g" "$W/o/src/vn/slm/Main.java"; sed -i "s/@KBMB@/$((KBSIZE/1000000))/g;s/@MODELMB@/$(grep -oE 'SIZE = [0-9]+' src/vn/slm/Main.java | head -1 | grep -oE '[0-9]+' | cut -c1-$(( $(grep -oE 'SIZE = [0-9]+' src/vn/slm/Main.java | head -1 | grep -oE '[0-9]+' | tr -d '\n' | wc -c) - 6 )))/g" "$W/o/assets/index.html"
aapt package -f -m -J "$W/o/g" -M AndroidManifest.xml -S res -I $J
javac -nowarn -source 8 -target 8 -encoding UTF-8 -bootclasspath $J -d "$W/o/c" "$W"/o/src/vn/slm/*.java "$W/o/g/vn/slm/R.java" -Xlint:none
dalvik-exchange --dex --min-sdk-version=26 --output="$W/o/classes.dex" "$W/o/c"
aapt package -f -M AndroidManifest.xml -S res -A "$W/o/assets" -I $J -F "$W/o/a.apk"; (cd "$W/o" && zip -q -r a.apk classes.dex lib)
K=${KEY:-$W/slm.keystore}; [ -f "$K" ] || keytool -genkeypair -keystore "$K" -storepass slmviet -alias slm -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=SLM Viet" 2>/dev/null
zipalign -f -p 4 "$W/o/a.apk" "$W/o/b.apk"; apksigner sign --ks "$K" --ks-pass pass:slmviet --out "${OUT:-SLM-Viet.apk}" "$W/o/b.apk"; apksigner verify --min-sdk-version 26 "${OUT:-SLM-Viet.apk}" && ls -la "${OUT:-SLM-Viet.apk}"
