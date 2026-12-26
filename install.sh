#!/usr/bin/env bash
# 二向箔 一键上手：检查环境 → 看能不能跑 → 告诉你下一步
set -e
cd "$(dirname "$0")"

PY=${PY:-python3}
command -v "$PY" >/dev/null || { echo "没找到 python3，先装一个 Python 3.8+"; exit 1; }
echo "Python：$($PY -V)"

echo "→ 跑一遍自测（不脏正本）"
$PY -m unittest discover -s tests >/dev/null && echo "  自测全过"

echo "→ 跑一遍闭环演示"
$PY 二向箔.py 1 | tail -1

echo
echo "装好了。下一步："
echo "  python3 二向箔.py                  # 看门口牌子，按号用"
echo "  python3 定时/挂守夜.py 装           # 每天自动守夜"
echo "  python3 定时/挂守夜.py 看"
