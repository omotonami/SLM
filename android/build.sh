#!/bin/bash
# Dựng APK trên Ubuntu: apt install aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk-headless binutils-aarch64-linux-gnu
set -e; cd "$(dirname "$0")"; V=b12110; W=${WORK:-/tmp/slmapk}; J=/usr/lib/android-sdk/platforms/android-23/android.jar
python3 gen_js.py; python3 test_giong.py; mkdir -p "$W"; [ -d "$W/llama-$V" ] || curl -sL https://github.com/ggml-org/llama.cpp/releases/download/$V/llama-$V-bin-android-arm64.tar.gz | tar xz -C "$W"
rm -rf "$W/o"; mkdir -p "$W/o/lib/arm64-v8a" "$W/o/c"; L="$W/llama-$V"; O="$W/o/lib/arm64-v8a"
cp $L/libllama-server-impl.so $L/libllama-common.so $L/libllama.so $L/libmtmd.so $L/libggml.so $L/libggml-base.so $L/libggml-cpu-*.so $O/; cp $L/llama-server $O/libslmserver.so; aarch64-linux-gnu-strip $O/*.so
javac -nowarn -source 8 -target 8 -encoding UTF-8 -bootclasspath $J -d "$W/o/c" src/vn/slm/*.java -Xlint:none
dalvik-exchange --dex --min-sdk-version=26 --output="$W/o/classes.dex" "$W/o/c"
aapt package -f -M AndroidManifest.xml -S res -A assets -I $J -F "$W/o/a.apk"; (cd "$W/o" && zip -q -r a.apk classes.dex lib)
K=${KEY:-$W/slm.keystore}; [ -f "$K" ] || keytool -genkeypair -keystore "$K" -storepass slmviet -alias slm -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=SLM Viet" 2>/dev/null
zipalign -f -p 4 "$W/o/a.apk" "$W/o/b.apk"; apksigner sign --ks "$K" --ks-pass pass:slmviet --out "${OUT:-SLM-Viet.apk}" "$W/o/b.apk"; apksigner verify --min-sdk-version 28 "${OUT:-SLM-Viet.apk}" && ls -la "${OUT:-SLM-Viet.apk}"
