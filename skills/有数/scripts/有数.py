#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""有数：按证据定档、留痕复盘、连续翻车熔断。

用法：
  python3 有数.py 判 --来源 2 --验证 是 --风险 低 --可逆 是 --任务 "查XX"
  python3 有数.py 回填 --结果 对
  python3 有数.py 看

账本默认在 ~/.doubao/agent_mode/workspace/有数账.jsonl，可用 --账 指定。
"""
import argparse
import json
import os
import sys
import time
from collections import Counter

DEFAULT_LEDGER = os.path.join(os.path.expanduser("~"), ".doubao", "agent_mode", "workspace", "有数账.jsonl")
ACTIONS = {
    "打架": "摊开冲突，不选边；补证或升级找瓦力",
    "无知": "说不知道；先查、先问、先验，不硬答",
    "超纲": "收着来，留余量，找外援或让瓦力拍板",
    "半知": "小步草案，标不确定，边做边验",
    "有底": "直接办，关键处留复核",
}


def load(path):
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return rows


def append(path, row):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def last_closed(rows, n=3):
    closed = [r for r in rows if r.get("结果") in ("估高", "估低", "对")]
    return closed[-n:]


def broken(rows):
    tail = last_closed(rows, 3)
    return len(tail) == 3 and all(r.get("结果") in ("估高", "估低") for r in tail)


def decide(src, verified, risk, reversible, conflict):
    if conflict:
        return "打架"
    if src <= 0 and not verified:
        return "无知"
    if risk == "高" or not reversible:
        return "超纲"
    if src < 2 or not verified:
        return "半知"
    return "有底"


def cmd_judge(a):
    rows = load(a.ledger)
    stance = decide(a.src, a.verified == "是", a.risk, a.reversible == "是", a.conflict)
    action = ACTIONS[stance]
    if broken(rows):
        stance, action = "熔断", "停手，找瓦力一起复核判据；先别继续拍板"
    rid = max([r.get("序号", 0) for r in rows], default=0) + 1
    row = {
        "序号": rid,
        "时间": time.strftime("%Y-%m-%d %H:%M:%S"),
        "任务": a.task or "",
        "输入": {
            "来源": a.src,
            "验证": a.verified,
            "风险": a.risk,
            "可逆": a.reversible,
            "冲突": bool(a.conflict),
        },
        "档位": stance,
        "动作": action,
        "结果": "待验",
    }
    if not a.no_record:
        append(a.ledger, row)
    print(f"#{rid} 【{stance}】{action}")
    if not a.no_record:
        print(f"已记账：{a.ledger}")
    return 0


def cmd_mark(a):
    rows = load(a.ledger)
    target = None
    if a.id is not None:
        for r in rows:
            if r.get("序号") == a.id:
                target = r
                break
    else:
        for r in reversed(rows):
            if r.get("结果") == "待验":
                target = r
                break
    if target is None:
        print("没找到要回填的记录。")
        return 1
    target["结果"] = a.result
    target["回填时间"] = time.strftime("%Y-%m-%d %H:%M:%S")
    if a.note:
        target["备注"] = a.note
    with open(a.ledger, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    warn = "｜已触发熔断" if broken(rows) else ""
    print(f"#{target['序号']} 回填为【{a.result}】{warn}")
    return 0


def cmd_show(a):
    rows = load(a.ledger)
    if not rows:
        print("账本还是空的。")
        return 0
    res = Counter(r.get("结果", "待验") for r in rows)
    stances = Counter(r.get("档位", "?") for r in rows)
    closed = res.get("对", 0) + res.get("估高", 0) + res.get("估低", 0)
    print(f"共 {len(rows)} 条｜待验 {res.get('待验', 0)}｜已回填 {closed}（对 {res.get('对', 0)}、估高 {res.get('估高', 0)}、估低 {res.get('估低', 0)}）")
    print("档位分布：" + "、".join(f"{k} {v}" for k, v in stances.items()))
    if broken(rows):
        print("状态：熔断（最近 3 条连续估高/估低，停手复核）")
    elif closed == 0:
        print("状态：还没回填，校准率暂无")
    else:
        print(f"状态：正常｜准确率 {res.get('对', 0) / closed:.0%}｜估高 {res.get('估高', 0) / closed:.0%}｜估低 {res.get('估低', 0) / closed:.0%}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="有数：按证据定档、留痕、复盘、熔断")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("判", help="按证据判档并记账")
    p.add_argument("--来源", dest="src", type=int, default=0, help="独立来源条数")
    p.add_argument("--验证", dest="verified", choices=("是", "否"), default="否")
    p.add_argument("--风险", dest="risk", choices=("低", "中", "高"), default="中")
    p.add_argument("--可逆", dest="reversible", choices=("是", "否"), default="是")
    p.add_argument("--冲突", dest="conflict", action="store_true")
    p.add_argument("--任务", dest="task", default="")
    p.add_argument("--账", dest="ledger", default=DEFAULT_LEDGER)
    p.add_argument("--不留痕", dest="no_record", action="store_true")
    p.set_defaults(fn=cmd_judge)

    p = sub.add_parser("回填", help="回填结果：对/估高/估低")
    p.add_argument("--结果", dest="result", choices=("对", "估高", "估低"), required=True)
    p.add_argument("--序号", dest="id", type=int)
    p.add_argument("--备注", dest="note", default="")
    p.add_argument("--账", dest="ledger", default=DEFAULT_LEDGER)
    p.set_defaults(fn=cmd_mark)

    p = sub.add_parser("看", help="看账与校准率")
    p.add_argument("--账", dest="ledger", default=DEFAULT_LEDGER)
    p.set_defaults(fn=cmd_show)

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())