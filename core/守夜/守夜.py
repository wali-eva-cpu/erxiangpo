#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""守夜.py — 每晚收口（二向箔 / self-running-agent）

按顺序做四件事，只输出一行汇总：
  1. 记忆收口   把当天原话收成一条每日摘要（core/记忆/记忆.py 摘要）
  2. 技能体检   skills/ 下所有技能过 lint（core/体检/skill_lint.py）
  3. 快照      给全仓打一份快照（core/回滚/回滚.py 快照 守夜）
  4. 复核       快照校验一遍，确认刚打的快照对得上

用法：python3 core/守夜/守夜.py
退出码：0 = 全过；1 = 有一步没过（汇总行照样打出来）
"""
import os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
MEM = os.path.join(ROOT, "core", "记忆", "记忆.py")
LINT = os.path.join(ROOT, "core", "体检", "skill_lint.py")
BACK = os.path.join(ROOT, "core", "回滚", "回滚.py")
SKILLS = os.path.join(ROOT, "skills")
LOG = os.path.join(ROOT, ".守夜", "日志.jsonl")


def run(*args):
    r = subprocess.run([PY, *args], capture_output=True, text=True)
    return r.returncode, (r.stdout.strip() or r.stderr.strip()).splitlines()[-1:] or [""]


def main():
    stop_flag = os.path.join(ROOT, ".停机")
    if os.path.exists(stop_flag):
        why = open(stop_flag, encoding="utf-8").read().strip() if os.path.exists(stop_flag) else ""
        print(f"{time.strftime('%Y-%m-%d %H:%M')} 守夜 已停机（停机开关打开：{why or '无原因'}），今晚不干活")
        return 0
    ok = True
    rc, out = run(MEM, "摘要")
    mem = out[0][:30] if out else ""
    rc1, out = run(LINT, SKILLS, "--brief")
    lint = (out[0] if out else "体检没输出")[:40]
    ok &= rc1 == 0
    rc2, out = run(BACK, "快照", "守夜")
    snap = (out[0] if out else "")[:30]
    ok &= rc2 == 0
    rc3, out = run(BACK, "验")
    chk = (out[0] if out else "")[:30]
    ok &= rc3 == 0 and "改过 0" in chk and "丢了 0" in chk

    line = f"{time.strftime('%Y-%m-%d %H:%M')} 守夜 {'全过' if ok else '有没过'}｜记忆 {mem}｜体检 {lint}｜快照 {snap}｜复核 {chk}"
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()