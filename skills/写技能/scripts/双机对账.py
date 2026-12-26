#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""双机对账（2026-12-25 立）

云主机和 Windows 上的技能目录各跑一遍，出两份清单，再比对。
只比 SKILL.md / references / scripts，.bak 备份件不参与。

用法：
  python3 双机对账.py --out 清单_云.json            # 生成清单（默认扫 .user_skills）
  python3 双机对账.py --out 清单_win.json --dir <Windows 的技能目录>
  python3 双机对账.py --diff 清单_云.json 清单_win.json   # 比对；一致返回 0，不一致返回 1
"""
import os, sys, json, hashlib, argparse

DEF = os.path.expanduser("~/.doubao/agent_mode/workspace/.user_skills")
KEEP = ("SKILL.md",)
SKIP_DIR = ("references", "scripts", "assets")


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def walk(root, skip_prefix=("doubao-",)):
    out = {}
    for name in sorted(os.listdir(root)):
        d = os.path.join(root, name)
        if not os.path.isdir(d):
            continue
        if any(name.startswith(x) for x in skip_prefix):
            continue   # 内置/官方的 doubao-* 技能由 builtin 层提供，不进用户库比对
        p = os.path.join(d, "SKILL.md")
        if os.path.exists(p):
            out[name + "/SKILL.md"] = [os.path.getsize(p), md5(p)]
        for sub in SKIP_DIR:
            sd = os.path.join(d, sub)
            if not os.path.isdir(sd):
                continue
            for dp, _, fs in os.walk(sd):
                for f in fs:
                    if ".bak_" in f or f.startswith("~"):
                        continue
                    fp = os.path.join(dp, f)
                    rel = os.path.relpath(fp, d).replace(os.sep, "/")
                    out[name + "/" + rel] = [os.path.getsize(fp), md5(fp)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--dir", default=DEF)
    ap.add_argument("--skip-prefix", default="doubao-",
                    help="跳过这些前缀的技能目录（默认 doubao-，内置技能由 builtin 层提供）")
    ap.add_argument("--diff", nargs=2)
    a = ap.parse_args()
    if a.diff:
        x = json.load(open(a.diff[0], encoding="utf-8"))
        y = json.load(open(a.diff[1], encoding="utf-8"))
        only_x = sorted(set(x) - set(y))
        only_y = sorted(set(y) - set(x))
        diff = sorted(k for k in set(x) & set(y) if x[k] != y[k])
        print(f"只有前者 {len(only_x)} ｜ 只有后者 {len(only_y)} ｜ 内容不同 {len(diff)}")
        for tag, lst in (("只在前者", only_x), ("只在后者", only_y), ("内容不同", diff)):
            for k in lst[:20]:
                print(f"  [{tag}] {k}")
        return 0 if not (only_x or only_y or diff) else 1
    pre = tuple(x for x in a.skip_prefix.split(",") if x)
    m = walk(a.dir, pre)
    js = json.dumps(m, ensure_ascii=False, indent=0, sort_keys=True)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(js)
        print(f"{len(m)} 个文件 -> {a.out}")
    else:
        print(js)
    return 0


if __name__ == "__main__":
    sys.exit(main())
