#!/usr/bin/env bash
# 通用安卓 APK 打包骨架（无 Gradle，纯 build-tools 五步）
# 用法：VERSION_NAME=x.y.z VERSION_CODE=NN bash build.sh
# 拷到自己工程根目录后，只改下面这几行变量即可。
set -euo pipefail
cd "$(dirname "$0")"

APP_NAME="小满小脑"                                   # 产物名：dist/${APP_NAME}_v${VERSION_NAME}.apk
PKG="cn.wuming.xiaoman"                               # 包名（与 AndroidManifest.xml 一致）
MANIFEST="app/AndroidManifest.xml"                    # 清单（Java 包名对应 src 目录）
RES_DIR="app/res"                                     # 资源目录
ASSETS_DIR="app/assets"                               # assets 目录（HTML/JS 都放这）
SRC_DIR="app/src"                                     # Java 源码根
KEYSTORE="release.keystore"                           # 签名 keystore（没有就 keytool 生成）
KS_PASS="evaevaeva"                                   # storepass = keypass
KS_ALIAS=""                                           # 留空 = keystore 里第一个别名

SDK="${ANDROID_SDK:-/home/user/android-sdk}"
BT="$SDK/build-tools/34.0.0"
PLATFORM="$SDK/platforms/android-34/android.jar"
export JAVA_HOME="${JAVA_HOME:-/home/user/android-build/jdk17}"
export PATH="$JAVA_HOME/bin:$PATH"

VER_NAME="${VERSION_NAME:?缺 VERSION_NAME，例 3.2.4}"
VER_CODE="${VERSION_CODE:?缺 VERSION_CODE，例 19}"
OUT="dist/${APP_NAME}_v${VER_NAME}.apk"
BUILD="build"

mkdir -p "$BUILD/gen" "$BUILD/classes" "$BUILD/dex" dist
rm -rf "$BUILD/gen" "$BUILD/classes" "$BUILD/dex" && mkdir -p "$BUILD/gen" "$BUILD/classes" "$BUILD/dex"

echo "== 1/7 aapt2 compile"
"$BT/aapt2" compile --dir "$RES_DIR" -o "$BUILD/res.zip"

echo "== 2/7 aapt2 link"
"$BT/aapt2" link -o "$BUILD/base.apk" -I "$PLATFORM" \
  --manifest "$MANIFEST" --java "$BUILD/gen" \
  -A "$ASSETS_DIR" \
  --min-sdk-version 24 --target-sdk-version 34 \
  --version-code "$VER_CODE" --version-name "$VER_NAME" \
  --auto-add-overlay "$BUILD/res.zip"

echo "== 3/7 javac"
find "$SRC_DIR" "$BUILD/gen" -name '*.java' > "$BUILD/sources.txt"
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options \
  -bootclasspath "$PLATFORM" -d "$BUILD/classes" @"$BUILD/sources.txt"

echo "== 4/7 d8 → classes.dex"
jar cf "$BUILD/classes.jar" -C "$BUILD/classes" .
"$BT/d8" --release --min-api 24 --lib "$PLATFORM" --output "$BUILD/dex" "$BUILD/classes.jar"
(cd "$BUILD/dex" && zip -q -X ../base.apk classes.dex)

echo "== 5/7 zipalign"
"$BT/zipalign" -f -p 4 "$BUILD/base.apk" "$BUILD/aligned.apk"

echo "== 6/7 签名"
if [ ! -f "$KEYSTORE" ]; then
  keytool -genkeypair -keystore "$KEYSTORE" -storepass "$KS_PASS" -keypass "$KS_PASS" \
    -alias "$PKG" -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=$APP_NAME,O=Wuming,C=CN" >/dev/null 2>&1
fi
ALIAS_OPT=()
[ -n "$KS_ALIAS" ] && ALIAS_OPT=(--ks-key-alias "$KS_ALIAS")
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass "pass:$KS_PASS" --key-pass "pass:$KS_PASS" \
  "${ALIAS_OPT[@]}" --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out "$OUT" "$BUILD/aligned.apk"

echo "== 7/7 验签 + 过闸"
"$BT/apksigner" verify --verbose --print-certs "$OUT" | sed -n '1,8p'
GATE="$(dirname "$0")/references/闸.py"; [ -f "$GATE" ] || GATE="$(dirname "$0")/../references/闸.py"
if [ -f "$GATE" ]; then python3 "$GATE" "$OUT"; else echo "（没带闸.py，记得手动过闸）"; fi
ls -la "$OUT"
echo "BUILD_OK $OUT (versionName=$VER_NAME versionCode=$VER_CODE)"