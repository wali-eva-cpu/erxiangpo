#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""账本.py — 花费账本 + 日预算（二向箔 / self-running-agent）

抄自 Omega 的 spend ledger：每花一笔就落盘，超过当天预算就亮红（exit 2）。

用法：
  python3 账本.py 预算 <金额>       # 设每天的花费上限（元）
  python3 账本.py 记 <金额> <说明> [--模型 名字] [--硬闯]  # 记一笔；会超预算就直接拦住（exit 2）
  python3 账本.py 够 <金额>         # 问还剩的钱够不够这一笔；不够 exit 2
  python3 账本.py 看                # 今日已花 / 日预算 / 还剩；超了 exit 2
  python3 账本.py 分                # 今日花费按模型（没写模型就按说明）拆开看
  python3 账本.py 列                # 最近 10 笔
抄 WeKnora 的「用量预算闸」：不是花了才亮红，而是花之前先拦。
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


def remaining():
    """今天还剩多少钱可花；没设预算就返回 None（不设闸）。"""
    b = budget()
    if b <= 0:
        return None
    return b - spent_today()


def can_spend(amount):
    left = remaining()
    return left is None or float(amount) <= left + 1e-9


def add(amount, note, model="", force=False):
    amt = float(amount)
    left = remaining()
    if not force and not can_spend(amt):
        print(f"拦住：这笔 {amt:g} 元会让今日花费变成 {spent_today() + amt:g} 元，超日预算 {budget():g} 元（还剩 {left:g}）。没记账。")
        return 2
    os.makedirs(MEM, exist_ok=True)
    rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "amount": amt, "note": note}
    if model:
        rec["model"] = model
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush(); os.fsync(f.fileno())
    print(f"已记账：{amt:g} 元 {note}" + (f"（模型：{model}）" if model else ""))
    show()
    return 0


def check(amount):
    """花之前问一句：够不够。"""
    left = remaining()
    if left is None:
        print(f"没设日预算，不拦（这笔 {float(amount):g} 元）")
        return 0
    if float(amount) <= left + 1e-9:
        print(f"够：还剩 {left:g} 元，这笔 {float(amount):g} 元")
        return 0
    print(f"不够：还剩 {left:g} 元，这笔要 {float(amount):g} 元")
    return 2


def split():
    """今日花费按模型拆开（没写模型的归到说明）。"""
    t = _today()
    by = {}
    for r in _records():
        if not str(r.get("t", "")).startswith(t):
            continue
        k = r.get("model") or r.get("note") or "未分类"
        by[k] = by.get(k, 0.0) + float(r.get("amount", 0))
    if not by:
        print("今天还没花钱")
        return 0
    for k, v in sorted(by.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v:g} 元")
    print(f"合计 {sum(by.values()):g} 元" + (f" / 日预算 {budget():g} 元" if budget() > 0 else ""))
    return 0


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
        rest, model, force = [], "", False
        i = 2
        while i < len(a):
            if a[i] in ("--模型", "--model") and i + 1 < len(a):
                model = a[i + 1]; i += 2
            elif a[i] in ("--硬闯", "--force"):
                force = True; i += 1
            else:
                rest.append(a[i]); i += 1
        sys.exit(add(a[1], " ".join(rest), model=model, force=force))
    elif c == "够" and len(a) > 1:
        sys.exit(check(a[1]))
    elif c == "看":
        sys.exit(show())
    elif c == "分":
        sys.exit(split())
    elif c == "列":
        list_()
    else:
        print(__doc__)