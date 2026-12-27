#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# -*- coding: utf-8 -*-
"""账本.py — 花费账本 + 日预算（二向箔 / self-running-agent）

抄自 Omega 的 spend ledger：每花一笔就落盘，超过当天预算就亮红（exit 2）。

用法：
  python3 账本.py 预算 <金额>       # 设每天的花费上限（元）
  python3 账本.py 记 <金额> <说明>   # 记一笔花费
  python3 账本.py 看                # 今日已花 / 日预算 / 还剩；超了 exit 2
  python3 账本.py 列                # 最近 10 笔
数据落在 memory/账本.jsonl、memory/预算.json，零依赖。
"""
import json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEM = os.path.join(ROOT, "memory")
LOG = os.path.join(MEM, "账本.jsonl")
BUD = os.path.join(MEM, "预算.json")


def _today():
    return time.strftime("%Y-%m-%d")


def _records():
    if not os.path.exists(LOG):
        return []
    out = []
    for line in open(LOG, encoding="utf-8"):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def set_budget(amount):
    os.makedirs(MEM, exist_ok=True)
    with open(BUD, "w", encoding="utf-8") as f:
        json.dump({"日预算": float(amount)}, f, ensure_ascii=False)
    print(f"日预算已设：{float(amount):g} 元")


def budget():
    if os.path.exists(BUD):
        try:
            return float(json.load(open(BUD, encoding="utf-8")).get("日预算", 0))
        except Exception:
            return 0.0
    return 0.0


def spent_today():
    t = _today()
    return sum(float(r.get("amount", 0)) for r in _records() if str(r.get("t", "")).startswith(t))


def add(amount, note):
    os.makedirs(MEM, exist_ok=True)
    rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "amount": float(amount), "note": note}
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush(); os.fsync(f.fileno())
    print(f"已记账：{float(amount):g} 元 {note}")
    show()


def show():
    s = spent_today()
    b = budget()
    if b <= 0:
        print(f"今日已花 {s:g} 元（还没设日预算：跑 账本.py 预算 <金额>）")
        return 0
    left = b - s
    if left < 0:
        print(f"今日已花 {s:g} 元 / 日预算 {b:g} 元 → 超了 {-left:g} 元，亮红")
        return 2
    print(f"今日已花 {s:g} 元 / 日预算 {b:g} 元 / 还剩 {left:g} 元")
    return 0


def list_():
    for r in _records()[-10:]:
        print(f"{r.get('t','')}  {r.get('amount','')} 元  {r.get('note','')}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    c = a[0]
    if c == "预算" and len(a) > 1:
        set_budget(a[1])
    elif c == "记" and len(a) > 2:
        add(a[1], " ".join(a[2:]))
    elif c == "看":
        sys.exit(show())
    elif c == "列":
        list_()
    else:
        print(__doc__)