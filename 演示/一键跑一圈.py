#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键跑一圈.py — 把二向箔的闭环当面试一遍（约 3 秒）

走五步：
  1. 记记忆        往四层记忆里记两条原话，搜一下能搜到
  2. 守夜          收口 + 技能体检 + 打快照 + 复核
  3. 故意改坏      把 README.md 末尾塞一行垃圾
  4. 验            快照校验报出「改过 1」
  5. 回 → 再验     一键还原，校验回到「改过 0、丢了 0」

用法：python3 演示/一键跑一圈.py
退出码：0 = 五步全过
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
MEM = os.path.join(ROOT, "core", "记忆", "记忆.py")
NIGHT = os.path.join(ROOT, "core", "守夜", "守夜.py")
BACK = os.path.join(ROOT, "core", "回滚", "回滚.py")
README = os.path.join(ROOT, "README.md")


def run(*args):
    r = subprocess.run([PY, *args], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    return r.returncode


def latest_snap():
    d = os.path.join(ROOT, ".回滚", "snapshots")
    return sorted(os.listdir(d))[-1] if os.path.isdir(d) else None


print("【1 记记忆】")
ok = run(MEM, "记", "原话", "演示：今晚把二向箔跑一圈") == 0
ok &= run(MEM, "记", "事实", "二向箔五层：底盘、记忆、技能、渠道、产出") == 0
ok &= run(MEM, "搜", "二向箔") == 0

print("\n【2 守夜】")
ok &= run(NIGHT) == 0
snap = latest_snap()

print(f"\n【3 故意改坏】往 README.md 末尾塞一行垃圾（快照 {snap}）")
with open(README, "a", encoding="utf-8") as f:
    f.write("\n<!-- 故意改坏的一行 -->\n")

print("\n【4 验】")
ok &= run(BACK, "验", snap) == 0

print("\n【5 回 → 再验】")
ok &= run(BACK, "回", snap) == 0
ok &= run(BACK, "验", snap) == 0

print("\n结论：" + ("五步全过，闭环是通的" if ok else "有一步没过，看上面输出"))
sys.exit(0 if ok else 1)