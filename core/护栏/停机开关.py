#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""停机开关.py — 一票停机（二向箔 / self-running-agent）

抄自 Ouroboros 的 operator stop path：不管它自己在忙什么，人一句话就能叫停。
开关打开（.停机 文件在）时，守夜看到就直接说「已停机」不干活。

用法：
  python3 停机开关.py 停 [原因]   # 打开停机开关（停）
  python3 停机开关.py 看           # 看现在是开是关
  python3 停机开关.py 开           # 关掉停机开关（恢复干活，别跟"开/关"绕：开=开机）
"""
import os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FLAG = os.path.join(ROOT, ".停机")


def is_stopped():
    return os.path.exists(FLAG)


def reason():
    try:
        return open(FLAG, encoding="utf-8").read().strip()
    except OSError:
        return ""


def stop(why=""):
    with open(FLAG, "w", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {why}".strip())
    print("已停机（停机开关打开）：守夜会停下不干活，要恢复跑「停机开关.py 开」")


def start():
    if os.path.exists(FLAG):
        os.remove(FLAG)
    print("已开机（停机开关关掉），守夜恢复正常")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    c = a[0]
    if c == "停":
        stop(" ".join(a[1:]))
    elif c == "看":
        print("已停机：" + reason() if is_stopped() else "在干活（没停机）")
    elif c == "开":
        start()
    else:
        print(__doc__)