#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""防编闸：扫回执/报告里的「无出处数字」与「空口断言」。

用法：
    python3 防编.py <file.md> [<file2.md> ...]
    python3 防编.py --today            # 扫正本 12_清单与回执 下今天改过的 .md
退出码：0 全绿 / 1 有红
"""
import os
import re
import sys
import glob
import datetime

ROOT = os.environ.get("防编ROOT") or os.getcwd()  # 在正本目录下跑；跨机不用改代码
DIR = os.path.join(ROOT, "12_清单与回执")

NUM = re.compile(r"\d")
# 出处标记：能被人复核的东西
EVID = re.compile(
    r"(https?://|token|folder|md5|MD5|实测|实跑|跑过|跑完|跑出|查了|数到|命中|exit|EXIT|\.md|\.py|\.json|\.html|/home/|verify|curl|wc -l|[0-9a-f]{8,})"
)
CLAIM = re.compile(r"(已完成|全过|全绿|一致|清完|补齐|搞定|都好了|无残留|一天不缺|无重号)")
SKIP = re.compile(r"^\s*(#|>|\||\d+[\.、]\s|\-\s|\*\s|\s*$)")

def scan(path):
    hits = []
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except Exception as e:
        return [(-1, f"读不了：{e}")]
    prev_evidence = True
    for i, line in enumerate(lines, 1):
        if SKIP.match(line):
            prev_evidence = True
            continue
        has_ev = bool(EVID.search(line))
        has_num = bool(NUM.search(line))
        has_claim = bool(CLAIM.search(line))
        if (has_num or has_claim) and not has_ev and not prev_evidence:
            why = "无出处数字" if has_num else "空口断言"
            hits.append((i, f"[{why}] {line.strip()[:110]}"))
        prev_evidence = has_ev
    return hits

def main():
    args = [a for a in sys.argv[1:] if a != "--today"]
    files = args
    if not args:
        today = datetime.date.today()
        files = [f for f in glob.glob(os.path.join(DIR, "*.md"))
                 if datetime.date.fromtimestamp(os.path.getmtime(f)) == today]
    if not files:
        print("🟢 无编造｜今天没有可扫的文件")
        return 0
    total, red = 0, 0
    for f in files:
        f = f if os.path.isabs(f) else os.path.join(ROOT, f)
        hits = scan(f)
        total += 1
        if hits:
            red += 1
            print(f"🔴 {os.path.basename(f)}")
            for ln, msg in hits[:12]:
                print(f"   {ln}: {msg}")
            if len(hits) > 12:
                print(f"   …另 {len(hits)-12} 行")
    print(f"\n扫 {total} 个文件｜有红 {red} 个")
    if red:
        print(f"🔴 命中 {red} 个文件：这些数字或断言没有出处，补出处或删数字再交付")
        return 1
    print("🟢 无编造")
    return 0

if __name__ == "__main__":
    sys.exit(main())
