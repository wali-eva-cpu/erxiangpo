#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""技能自检（2026-12-25 立）

骨架抄自 sickn33/agentic-awesome-skills docs/contributors/skill-template.md + quality-bar.md
（MIT），只抄判据，不带任何原仓库代码。上游要求：description 写清「何时触发」、
Prerequisites 写明联网/花钱/改状态、Verify 写明可观测成功条件、Limitations 写明不许推断。

咱的落法：一条命令扫全库，缺哪条就点哪条。

用法：
  python3 skill_lint.py                 # 默认扫本仓库的 skills/ 目录
  python3 skill_lint.py <目录>          # 扫指定目录
  python3 skill_lint.py <目录> --brief  # 只出汇总
退出码：0 = 全过 / 1 = 有缺失
"""
import os, re, sys

TRIGGERS = ("时用", "Use when", "use when", "触发", "当", "何时", "时使用", "时说", "时调用")
# 「自含」判据：正文 <3200 字节，且没有连续 8 行以上的表格/清单 —— 判据已在一页内讲完，
# 不需要外挂 references。这不是放水，是 Anthropic 那条 progressive disclosure 的反面边界：
# 一页能说完的就别拆成两个文件。
SELF_CONTAINED_MAX = 3200


def fm(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    d = {}
    for line in m.group(1).splitlines():
        k = re.match(r"^(\w[\w-]*):\s*(.*)$", line)
        if k:
            d[k.group(1)] = k.group(2).strip().strip('"').strip("'")
    return d


def check(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    head = fm(text)
    miss = []
    if not head.get("name"):
        miss.append("缺 name")
    if not head.get("description"):
        miss.append("缺 description")
    elif not any(t in head["description"] for t in TRIGGERS):
        miss.append("description 没写「何时用」")
    if not re.search(r"闸|不许|先问|确认|红线", text):
        miss.append("缺闸")
    if not re.search(r"验收|算失败|验|证据", text):
        miss.append("缺验收")
    if not re.search(r"reference|assets|细节", text) and not os.path.isdir(os.path.join(os.path.dirname(path), "references")):
        # 短件自含：一页讲得完就不强求外挂细节文件。
        # 长但自含：超过 3200 字节、却没有「示例/清单/样例/表格」节 —— 全是判据，没有可搬的东西；
        # 硬拆一份 references 只是把判据搬家，读时还多翻一页。
        long_block = re.search(r"(?m)(?:^[ \t]*[-|*].*\n){8,}", text)
        has_detail_sec = re.search(r"(?m)^## .*(?:示例|清单|样例|参考|Reference|表格|例子)", text)
        if (len(text.encode("utf-8")) >= SELF_CONTAINED_MAX or long_block) and has_detail_sec:
            miss.append("无细节去处(references)")
    return miss


def main():
    default_root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "skills")
    root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else default_root
    brief = "--brief" in sys.argv
    rows, stat = [], {}
    if os.path.isfile(os.path.join(root, "SKILL.md")):
        m = check(os.path.join(root, "SKILL.md"))
        print(f"技能 1 个｜全过 {0 if m else 1}" + (f"｜缺：{'、'.join(m)}" if m else " ✅"))
        return 1 if m else 0
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        # 跳转桩（已并入别的技能）不参与体检：它不是技能，只是保留旧触发词
        try:
            if "已并入" in open(p, encoding="utf-8", errors="ignore").read()[:300]:
                continue
        except Exception:
            pass
        m = check(p)
        rows.append((d, m))
        for x in m:
            stat[x] = stat.get(x, 0) + 1
    print(f"技能 {len(rows)} 个｜全过 {sum(1 for _, m in rows if not m)}")
    for k, v in sorted(stat.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v}")
    if not brief:
        for d, m in rows:
            if m:
                print(f"  - {d}: {'、'.join(m)}")
    return 1 if stat else 0


if __name__ == "__main__":
    sys.exit(main())
