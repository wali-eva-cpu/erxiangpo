"""守门员入口：任何自家程序一行接入。
    from zhichao.gate import ask
    r = ask("用Python写快速排序")            # 文本
    r = ask("这个图里是什么图形", image=arr)  # 图（32×32 灰度 0..1）
会答 → r["answered"]=True，r["answer"] 是结果；不会 → r["answered"]=False，上游再去问大模型。
"""
import json
import os
import time

from . import router as R
from . import synth
from . import vision as V
from .sandbox import compile_safe, run_code

CAP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "胶囊")


def _caps():
    with open(os.path.join(CAP, "L7_算法.json"), encoding="utf-8") as f:
        l7 = json.load(f)
    with open(os.path.join(CAP, "L1_看图.json"), encoding="utf-8") as f:
        l1 = json.load(f)
    return l7, l1


def ask(q, image=None):
    t0 = time.perf_counter()
    rt = R.route(q)
    out = {"answered": False, "route": rt, "answer": None, "source": None,
           "reason": rt["reason"], "ms": 0.0}
    sk = rt["skill"]
    if sk in ("quicksort", "dijkstra"):
        l7, _ = _caps()
        cap = l7["skills"][sk]
        code = compile_safe(cap["source"])
        if sk == "quicksort":
            cases, checker, fname = synth.qs_tests(), synth.check_quicksort, "quick_sort"
        else:
            cases, checker, fname = synth.dijkstra_tests(), synth.check_dijkstra, "dijkstra"
        ok, _ = checker(lambda *a: run_code(code, fname, a), cases)
        out.update(answered=bool(ok), answer=cap["source"].rstrip(), source=f"L7胶囊/{sk}",
                   reason=f"沙盒单测 {len(cases)}/{len(cases)} 全过" if ok else "沙盒单测未过，拒答")
    elif sk == "shape":
        if image is None:
            out["reason"] = "命中 L1 看图胶囊，但没给图"
        else:
            _, l1 = _caps()
            name, conf = V.predict(l1, image)
            if name is None:
                out["reason"] = f"看不准（置信度 {conf:.0%}）→ 拒答"
            else:
                out.update(answered=True, answer=name, source="L1胶囊/shape",
                           reason=f"置信度 {conf:.0%}")
    out["ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return out
