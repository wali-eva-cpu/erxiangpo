#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""八组件自查.py — 拿 Harness²（Google Research）的 8 个组件给二向箔照一面镜子

Harness² 把 agent 的「套具」拆成八个可编辑组件：
  系统提示词 / 护栏 / 记忆 / 工具说明 / 子代理 / 技能 / 脚本 / 插件
这里逐项看二向箔有没有：有就打 ✓，能顶上但只算半样就打 ◐，没有就打 ✗。

用法：python3 core/体检/八组件自查.py [--brief]
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# (组件, 对应的东西, 说明)
ITEMS = [
    ("系统提示词", ["二向箔_总纲.md", "README.md"], "总纲 + 门口牌子：它是什么、怎么用"),
    ("护栏", ["core/护栏/护栏.py", "core/护栏/停机开关.py"], "要审批的动作 + 日预算账本 + 一票停机"),
    ("记忆", ["core/记忆/记忆.py"], "四层记忆：原话→事实→摘要→画像，带来源/有效期/遗忘"),
    ("工具说明", ["tools/README.md"], "工具怎么用、有哪些脚本"),
    ("子代理", ["tools/dispatch.py"], "派活脚本（把活分出去）"),
    ("技能", ["skills"], "技能库文件夹（SKILL.md）"),
    ("脚本", ["core/守夜/守夜.py", "core/回滚/回滚.py"], "守夜 + 快照回滚"),
    ("插件", ["定时/挂守夜.py", "install.sh"], "外挂：定时挂守夜、一键上手"),
]


def main():
    brief = "--brief" in sys.argv
    rows, full, half, none = [], 0, 0, 0
    for name, paths, note in ITEMS:
        have = [p for p in paths if os.path.exists(os.path.join(ROOT, p))]
        if len(have) == len(paths):
            mark, full = "✓", full + 1
        elif have:
            mark, half = "◐", half + 1
        else:
            mark, none = "✗", none + 1
        rows.append((mark, name, note, have))
    if brief:
        print(f"八组件自查：✓{full} ◐{half} ✗{none}（共 8）")
    else:
        print("Harness² 八组件 · 二向箔自查")
        print("-" * 56)
        for mark, name, note, have in rows:
            print(f" {mark} {name:<6} {note}")
        print("-" * 56)
        print(f"合计：✓{full} ◐{half} ✗{none}（共 8）")
    sys.exit(0 if none == 0 else 1)


if __name__ == "__main__":
    main()