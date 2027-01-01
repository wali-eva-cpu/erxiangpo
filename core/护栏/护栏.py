#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""护栏.py — 权限边界（二向箔 / self-running-agent）

规矩写死：发消息、删除、付钱、改正本 这些动作要人点头（审批），当天有效；
其余动作直接放行。抄自 Omega / lmmslab harness 的 hard guards 口径。

用法：
  python3 护栏.py 列出            # 看哪些动作要审批
  python3 护栏.py 查 <动作>        # 放行 exit 0；要审批 exit 1
  python3 护栏.py 批 <动作>        # 人点了头：今天放行这个动作
  python3 护栏.py 清              # 撤掉今天的审批
数据落在 memory/护栏.json、memory/审批.json，零依赖。
"""
import json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEM = os.path.join(ROOT, "memory")
CFG = os.path.join(MEM, "护栏.json")
APP = os.path.join(MEM, "审批.json")
DEFAULT = {"需审批": ["发消息", "删除", "付钱", "改正本"]}


def _load(path, default):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            return default
    return default


def _save(path, obj):
    os.makedirs(MEM, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)


def config():
    c = _load(CFG, dict(DEFAULT))
    c.setdefault("需审批", list(DEFAULT["需审批"]))
    return c


def _today():
    return time.strftime("%Y-%m-%d")


def check(action):
    acts = config()["需审批"]
    if action in acts:
        app = _load(APP, {})
        if app.get(action) == _today():
            print(f"放行：{action}（今天已审批）")
            return 0
        print(f"要审批：{action}（先问人，点头后跑 护栏.py 批 {action}）")
        return 1
    print(f"放行：{action}")
    return 0


def approve(action):
    app = _load(APP, {})
    app[action] = _today()
    _save(APP, app)
    print(f"已审批：{action}（今天有效，到 {_today()} 23:59）")
    return 0


def clear():
    _save(APP, {})
    print("已撤掉今天的审批")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    c = a[0]
    if c == "列出":
        cfg = config()
        _save(CFG, cfg)
        print("要审批的动作：" + "、".join(cfg["需审批"]))
    elif c == "查" and len(a) > 1:
        sys.exit(check(a[1]))
    elif c == "批" and len(a) > 1:
        sys.exit(approve(a[1]))
    elif c == "清":
        sys.exit(clear())
    else:
        print(__doc__)