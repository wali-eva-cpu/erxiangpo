#!/usr/bin/env python3
"""智巢 L7 胶囊原型 CLI。用法：
  python3 main.py ask "用Python写快速排序"
  python3 main.py ask "红黑树插入平衡算法"
  python3 main.py 自测
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zhichao import router as R
from zhichao import synth
from zhichao import vision as V
from zhichao.sandbox import compile_safe, run_code, SandboxError

CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "胶囊")


def load_capsule():
    with open(os.path.join(CAP, "L7_算法.json"), encoding="utf-8") as f:
        return json.load(f)


def ask(q: str):
    rt = R.route(q)
    print(f"问：{q}")
    print(f"路由：{rt['ms']} ms ｜ 领域：{rt['domain'] or '—'} ｜ 熟悉度：{rt['familiarity']} ｜ 陌生概念比：{rt['unknown_ratio']:.0%}")
    if not rt["skill"]:
        print(f"答：这件事我还没学过，不能拿已学技能硬凑答案。（{rt['reason']}）")
        return None
    if rt["skill"] == "shape":
        print("答：L1 看图胶囊要配一张图，请用：python3 main.py 看图 测试/L1_看图样例.png")
        return None
    cap = load_capsule()["skills"][rt["skill"]]
    t0 = time.perf_counter()
    code = compile_safe(cap["source"])
    if rt["skill"] == "quicksort":
        cases = synth.qs_tests()
        checker = synth.check_quicksort
    else:
        cases = synth.dijkstra_tests()
        checker = synth.check_dijkstra
    fname = "quick_sort" if rt["skill"] == "quicksort" else "dijkstra"
    ok, bad = checker(lambda *a: run_code(code, fname, a), cases)
    ms = (time.perf_counter() - t0) * 1000
    print(f"答：命中已固化胶囊（{cap['name']}）→ 沙盒单测 {len(cases)}/{len(cases)} {'全过' if ok else '未过'}，实跑 {ms:.2f} ms")
    print("----- 生成的 Python 代码 -----")
    print(cap["source"].rstrip())
    print(f"-------------------------------")
    return cap["source"]


SELF_TESTS = [
    ("用Python写快速排序", "quicksort"),
    ("快排怎么写", "quicksort"),
    ("用python实现迪杰斯特拉最短路径", "dijkstra"),
    ("红黑树插入平衡算法", None),
    ("异步高并发网页爬虫", None),
    ("一维定态薛定谔方程", None),
    ("4维未知旋涡物理题", None),
    ("用Python写冒泡排序", None),  # 领域内但没教过这个算法
    ("帮我算矩阵的特征值", None),  # 其他领域，本胶囊没装
    ("这个图里是什么图形", "shape"),  # L1 看图胶囊
]


def selftest():
    passed = 0
    for q, want in SELF_TESTS:
        rt = R.route(q)
        got = rt["skill"]
        ok = got == want
        passed += ok
        print(("通过" if ok else "失败"), f"| {q} -> {got or '拒答'} ({rt['reason']})")
    print(f"路由自测：{passed}/{len(SELF_TESTS)}")
    cap = load_capsule()["skills"]
    for sk, casefn, checker, fname in [("quicksort", synth.qs_tests, synth.check_quicksort, "quick_sort"),
                                       ("dijkstra", synth.dijkstra_tests, synth.check_dijkstra, "dijkstra")]:
        code = compile_safe(cap[sk]["source"])
        cases = casefn()
        ok, bad = checker(lambda *a: run_code(code, fname, a), cases)
        print(f"沙盒单测 {sk}: {len(cases) - (0 if ok else 1)}/{len(cases)} {'全过' if ok else f'第{bad}题失败'}")
    print("胶囊结构：", json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "source"} for k, v in cap.items()}, ensure_ascii=False))


def see(path):
    """L1 看图：给一张 32×32 灰度的几何图，让看图胶囊答。"""
    from PIL import Image
    import numpy as np
    t0 = time.perf_counter()
    cap = json.load(open(os.path.join(CAP, "L1_看图.json"), encoding="utf-8"))
    img = Image.open(path).convert("L").resize((V.SIZE, V.SIZE), Image.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    name, conf = V.predict(cap, arr)
    ms = (time.perf_counter() - t0) * 1000
    print(f"图：{path}")
    if name is None:
        print(f"答：看不准（最高置信度 {conf:.0%} < {cap['abstain']:.0%}）→ 拒答，不瞎猜")
    else:
        print(f"答：{name}（置信度 {conf:.0%}，{ms:.2f} ms，胶囊 {os.path.getsize(os.path.join(CAP, 'L1_看图.json'))} B）")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "看图":
        see(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "自测":
        selftest()
    elif len(sys.argv) >= 3 and sys.argv[1] == "ask":
        ask(" ".join(sys.argv[2:]))
    else:
        print(__doc__)