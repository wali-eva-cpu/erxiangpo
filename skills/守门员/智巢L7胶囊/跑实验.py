#!/usr/bin/env python3
"""实验 B：自由探索模式 —— 无模板 AST 进化搜索 vs 四维旋涡仿真裁判。"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zhichao import explore as E

CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "胶囊")


def pd(kx, kv):
    return (("sub", ("mul", ("const", -kx), ("var", "x")), ("mul", ("const", kv), ("var", "vx"))),
            ("sub", ("mul", ("const", -kx), ("var", "y")), ("mul", ("const", kv), ("var", "vy"))))


def val(law, per_group=600, seed0=777):
    if isinstance(law, dict):
        ux, uy = law["ux"], law["uy"]
    else:
        ux, uy = law
    passed, mean, rates = E.evaluate_law(ux, uy, per_group=per_group, seed0=seed0)
    return {"组通过": f"{passed}/20", "总存活率": round(mean, 4), "pass": passed, "mean": mean}


def main():
    t0 = time.time()
    results = {}

    zero = (("const", 0.0), ("const", 0.0))
    damp = (("mul", ("const", -1.5), ("var", "vx")), ("mul", ("const", -1.5), ("var", "vy")))
    for name, law in [("无控制", zero), ("教科书阻尼(-1.5v)", damp)]:
        results[name] = {"law": [E.to_str(law[0]), E.to_str(law[1])], **val(law)}
        print(f"[{name}] {results[name]['组通过']}  存活率 {results[name]['总存活率']:.2%}  ({time.time()-t0:.1f}s)", flush=True)
    # 参考上界：手写 PD，仅作标尺，不参与搜索
    ref = pd(6, 4)
    results["手写PD参考(-6x-4vx, 仅标尺)"] = {"law": [E.to_str(ref[0]), E.to_str(ref[1])], **val(ref)}
    print(f"[手写PD参考] {results['手写PD参考(-6x-4vx, 仅标尺)']['组通过']}  存活率 {results['手写PD参考(-6x-4vx, 仅标尺)']['总存活率']:.2%}", flush=True)

    # 1) 单兵：80 种群 × 20 代
    t = time.time()
    solo = E.run_island(20261225, pop_n=100, gens=30, elite=4)
    r = val(solo)
    results["单兵(100x30)"] = {"law": [E.to_str(solo["ux"]), E.to_str(solo["uy"])], "训练适应度": round(solo["fit"], 4),
                            "耗时s": round(time.time() - t, 1), "字节": E.law_size(solo["ux"], solo["uy"]), **r}
    print(f"[单兵] {r['组通过']}  存活率 {r['总存活率']:.2%}  {results['单兵(100x30)']['字节']}B  ({time.time()-t:.1f}s)", flush=True)

    # 2) 12 无协作：12 岛各 14×8，互不相通
    t = time.time()
    nocollab = E.run_solo(20261225, islands=12, pop_n=20, gens=12)
    r = val(nocollab)
    results["12无协作(各20x12)"] = {"law": [E.to_str(nocollab["ux"]), E.to_str(nocollab["uy"])], "训练适应度": round(nocollab["fit"], 4),
                                 "耗时s": round(time.time() - t, 1), "字节": E.law_size(nocollab["ux"], nocollab["uy"]), **r}
    print(f"[12无协作] {r['组通过']}  存活率 {r['总存活率']:.2%}  {results['12无协作(各20x12)']['字节']}B  ({time.time()-t:.1f}s)", flush=True)

    # 3) 12 分身：隔离岛 + 全局最优残差接力
    t = time.time()
    swarm = E.run_swarm(20261225, islands=12, pop_n=20, gens=12)
    r = val(swarm)
    results["12分身(精英池+残差接力+精修)"] = {"law": [E.to_str(swarm["ux"]), E.to_str(swarm["uy"])], "训练适应度": round(swarm["fit"], 4),
                                   "耗时s": round(time.time() - t, 1), "字节": E.law_size(swarm["ux"], swarm["uy"]), **r}
    print(f"[12分身] {r['组通过']}  存活率 {r['总存活率']:.2%}  {results['12分身(精英池+残差接力+精修)']['字节']}B  ({time.time()-t:.1f}s)", flush=True)

    # 固化表现最好的搜索所得控制律
    best_name = max(["单兵(100x30)", "12无协作(各20x12)", "12分身(精英池+残差接力+精修)"], key=lambda k: (results[k]["pass"], results[k]["mean"]))
    best = results[best_name]
    out = {"capsule": "控制律", "version": "0.1.0", "获胜": best_name,
           "说明": "本机独立四维简化仿真，不是作者原仿真；只证明方法可复现",
           "law": {"ux": best["law"][0], "uy": best["law"][1]}, "字节": best["字节"],
           "实验": results,
           "固化时间": time.strftime("%Y-%m-%d %H:%M:%S")}
    json.dump(out, open(os.path.join(CAP, "控制律.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    size = os.path.getsize(os.path.join(CAP, "控制律.json"))
    print(f"\n[固化] 胶囊/控制律.json {size} B；获胜：{best_name}")
    print(f"ux = {best['law'][0]}\nuy = {best['law'][1]}")
    print(f"总耗时 {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()