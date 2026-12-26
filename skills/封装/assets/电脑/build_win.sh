#!/usr/bin/env bash
# 在 Linux 云主机上交叉打 Windows 便携包（Electron，不需要 Wine）
# 用法：bash build_win.sh [工程目录] [版本号]
# 工程目录结构： package.json  main.js  www/index.html
set -euo pipefail
APP_DIR="$(cd "${1:-.}" && pwd)"
VER="${2:-1.0.0}"
cd "$APP_DIR"

export PATH="/opt/nodejs/22/bin:$PATH"

echo "== 1/3 装依赖（首次会下 electron 约 100MB）"
[ -d node_modules/electron ] || npm i --no-audit --no-fund
# 把 electron 也装成 devDep 时，@electron/packager 会按 package.json 的 version 去下对应 win32 包

echo "== 2/3 打 win32 x64 包"
NAME="$(python3 -c "import json;print(json.load(open('package.json')).get('productName') or json.load(open('package.json'))['name'])")"
rm -rf dist
npx --yes @electron/packager . "$NAME" --platform=win32 --arch=x64 --out=dist --overwrite \
  --win32metadata.CompanyName="Wuming" --win32metadata.ProductName="$NAME" --app-version="$VER" --ignore="^/dist"

echo "== 3/3 压 zip"
OUT="dist/${NAME}-win32-x64.zip"
(cd dist && zip -qr "$(basename "$OUT")" "${NAME}-win32-x64")
ls -la "$OUT"
echo "BUILD_OK $OUT（把 zip 发给瓦力，解压双击 ${NAME}.exe）"
