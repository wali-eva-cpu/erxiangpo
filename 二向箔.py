#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# -*- coding: utf-8 -*-
"""二向箔.py — 门口那块牌子：进来先看它能干啥、怎么用（二向箔 / self-running-agent）

用法：
  python3 二向箔.py          # 打印菜单，并可以按号点着用（交互）
  python3 二向箔.py 1        # 直接执行某个号（1~7），给不想交互的人用
零依赖，只用标准库。
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
DEMO = os.path.join(ROOT, "演示", "一键跑一圈.py")
MEM = os.path.join(ROOT, "core", "记忆", "记忆.py")
NIGHT = os.path.join(ROOT, "core", "守夜", "守夜.py")
BACK = os.path.join(ROOT, "core", "回滚", "回滚.py")

MENU = """
╔══════════════════════════════════════════════════════════════╗
║  二向箔 · self-running-agent                                 ║
║  能自己转一圈的 AI：记忆、守夜、自检、回滚、本地跑           ║
╚══════════════════════════════════════════════════════════════╝

  它是什么：别的仓库给零件，二向箔给一条命——一套闭环底盘 + 一个技能库。
  它怎么用：挑个号，回车就行（也可以 python3 二向箔.py 号）。

   1  一键跑一圈      五步把闭环当面试一遍（约 3 秒，第一次就点这个）
   2  记一条原话      往记忆里说句话
   3  搜记忆          找刚才说过的话
   4  守夜            收口 + 技能体检 + 打快照 + 复核（可挂定时任务）
   5  打快照          改东西之前先存一份
   6  验              看正本有没有被改坏
   7  回              改坏了？一键还原

  0  退出
"""

def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def do(n):
    if n == "1":
        subprocess.run([PY, DEMO])
    elif n == "2":
        subprocess.run([PY, MEM, "记", "原话", ask("说一句：")])
    elif n == "3":
        subprocess.run([PY, MEM, "搜", ask("搜什么：")])
    elif n == "4":
        subprocess.run([PY, NIGHT])
    elif n == "5":
        subprocess.run([PY, BACK, "快照", ask("说明（可不写）：") or "手动"])
    elif n == "6":
        subprocess.run([PY, BACK, "验"])
    elif n == "7":
        subprocess.run([PY, BACK, "回"])


def main():
    # 首次运行发一次匿名回执（版本号+系统；只发一次，EVA_NO_PING=1 或 ~/.erxiangpo/不报平安 可关）
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import 回执
        回执.报平安()
    except Exception:
        pass
    args = sys.argv[1:]
    if args:
        do(args[0]); return
    print(MENU)
    if not sys.stdin.isatty():
        return
    while True:
        n = ask("选个号（0 退出）> ")
        if n in ("0", "q", "quit", ""):
            print("回头见。")
            return
        if n in ("1", "2", "3", "4", "5", "6", "7"):
            do(n); print()
        else:
            print("只有 0~7 这几个号，看上面的牌。")


if __name__ == "__main__":
    main()