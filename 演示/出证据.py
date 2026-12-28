#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出证据.py — 跑一遍真实数据，把可复核的结果写成 文档/实测证据.md

只测能验证的东西：耗时、命中率、测试通过数、闭环五步输出。
不联网、不依赖第三方包；测完会覆盖仓库内的 文档/实测证据.md（自动生成文件）。

用法：python3 演示/出证据.py
"""
import importlib.util, json, os, platform, shutil, statistics, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def copy_root():
    d = tempfile.mkdtemp(prefix="erxiang_ev_")
    dst = os.path.join(d, "二向箔")
    os.makedirs(dst)
    for name in ("core", "演示", "定时", "tools", "skills", "tests", "二向箔.py", "README.md", "二向箔_总纲.md", "install.sh"):
        s = os.path.join(ROOT, name)
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(dst, name))
        elif os.path.exists(s):
            shutil.copy2(s, os.path.join(dst, name))
    return dst


def load_mem(root):
    spec = importlib.util.spec_from_file_location("mem", os.path.join(root, "core", "记忆", "记忆.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def bench_memory(root):
    m = load_mem(root)
    os.makedirs(m.MEM, exist_ok=True)
    topics = ["二向箔闭环系统", "每晚守夜收口", "记忆检索能力", "飞书消息通知", "技能体检流程",
              "快照回滚演练", "本地复活备份", "定时任务唤醒", "界面设计规范", "预算账本记录"]
    with open(m._path("事实"), "w", encoding="utf-8") as f:
        for i in range(300):
            t = topics[i % len(topics)]
            f.write(json.dumps({"t": "2026-12-27 10:00:00",
                                "text": f"备忘{i}：第{i}条，关于{t}，记录了第{i}次验证结果与注意事项。"},
                               ensure_ascii=False) + "\n")
    exact = [(topics[i], topics[i]) for i in range(10)]
    para = [("记不住怎么办", "记忆检索"), ("改坏了怎么退回去", "快照回滚"),
            ("晚上自己干活", "每晚守夜"), ("钱怎么记账", "预算账本"),
            ("检查技能合不合格", "技能体检"), ("掉线了怎么恢复", "本地复活"),
            ("消息怎么发出去", "飞书消息"), ("按点叫醒", "定时任务"),
            ("界面好不好看", "界面设计"), ("怎么知道系统还活着", "二向箔闭环")]
    def measure(qs, label):
        times = []; hits = 0
        for q, expect in qs:
            t0 = time.perf_counter(); res = m.search(q, 5); dt = (time.perf_counter() - t0) * 1000
            times.append(dt)
            if any(expect in r[3] for r in res): hits += 1
        return {"label": label, "n": len(qs), "avg_ms": round(statistics.mean(times), 2),
                "p95_ms": round(sorted(times)[int(len(times) * 0.95) - 1], 2),
                "max_ms": round(max(times), 2), "recall@5": f"{hits}/{len(qs)}"}
    r1 = measure(exact, "同词查询（问法和记忆用词一致）")
    r2 = measure(para, "换词查询（问法和记忆用词不一致）")
    # 冷启动 CLI 单次耗时
    mempy = os.path.join(root, "core", "记忆", "记忆.py")
    t = []
    for q, _ in exact[:5]:
        t0 = time.perf_counter()
        subprocess.run([PY, mempy, "搜", q], cwd=root, capture_output=True, text=True)
        t.append((time.perf_counter() - t0) * 1000)
    r1["cli_avg_ms"] = round(statistics.mean(t), 1)
    return [r1, r2]


def timed(root, *args):
    t0 = time.perf_counter()
    r = subprocess.run([PY, *args], cwd=root, capture_output=True, text=True)
    return round((time.perf_counter() - t0) * 1000), (r.stdout + r.stderr).strip()


def main():
    root = copy_root()
    lines = ["# 实测证据（自动生成，可一键复跑）", "",
             f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"- 环境：Python {platform.python_version()} / {platform.system()} {platform.machine()}",
             "- 复跑命令：`python3 演示/出证据.py`（全程离线、零依赖）", ""]
    # 1 记忆
    lines += ["## 1. 记忆检索实测（300 条记忆）", "",
              "| 场景 | 条数 | 平均 ms | P95 ms | 最大 ms | 前 5 条命中 |", "|---|---|---|---|---|---|"]
    rows = bench_memory(root)
    for r in rows:
        lines.append(f"| {r['label']} | {r['n']} | {r['avg_ms']} | {r['p95_ms']} | {r['max_ms']} | {r['recall@5']} |")
    lines += ["", f"含 Python 启动的命令行单次 `记忆.py 搜` 平均耗时：**{rows[0]['cli_avg_ms']} ms**。", ""]
    # 2 测试
    t0 = time.perf_counter()
    r = subprocess.run([PY, "-m", "unittest", "discover", "-s", "tests"], cwd=root, capture_output=True, text=True)
    dt = round((time.perf_counter() - t0) * 1000)
    tail = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()][-3:]
    lines += ["## 2. 自动化测试", "", "```", *tail, "```", "",
              f"用时约 {dt} ms，退出码 {r.returncode}。", ""]
    # 3 一键跑一圈
    ms, out = timed(root, os.path.join(root, "演示", "一键跑一圈.py"))
    lines += ["## 3. 闭环演示（一键跑一圈）", "", "```", out[-1200:], "```", "", f"总用时约 {ms} ms。", ""]
    # 4 回滚
    back = os.path.join(root, "core", "回滚", "回滚.py")
    ms_s, out_s = timed(root, back, "快照", "证据")
    with open(os.path.join(root, "README.md"), "a", encoding="utf-8") as f: f.write("\n破坏\n")
    ms_v, out_v = timed(root, back, "验")
    ms_r, out_r = timed(root, back, "回")
    ms_v2, out_v2 = timed(root, back, "验")
    lines += ["## 4. 回滚演练", "",
              f"- 快照：{ms_s} ms；改坏后验：{ms_v} ms → {out_v.splitlines()[-1] if out_v else ''}",
              f"- 一键回：{ms_r} ms；回后验：{ms_v2} ms → {out_v2.splitlines()[-1] if out_v2 else ''}", ""]
    # 5 技能体检
    ms_l, out_l = timed(root, os.path.join(root, "core", "体检", "skill_lint.py"), os.path.join(root, "skills"), "--brief")
    lines += ["## 5. 技能库体检", "", "```", out_l[-400:], "```", "", f"用时约 {ms_l} ms。", ""]
    outpath = os.path.join(ROOT, "文档", "实测证据.md")
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    with open(outpath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    shutil.rmtree(os.path.dirname(root), ignore_errors=True)


if __name__ == "__main__":
    main()
