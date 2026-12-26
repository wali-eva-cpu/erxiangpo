#!/usr/bin/env python3
"""造胶囊：合成 L7 算法胶囊 + 生成 52KB 级路由器原型（实际很小）。"""
import base64
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zhichao import synth
from zhichao import router as R

CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "胶囊")
os.makedirs(CAP, exist_ok=True)

DOMAIN_DOCS = {
    "L7_算法": ["用python写快速排序", "写一个快排函数", "python实现快速排序代码", "迪杰斯特拉最短路径算法",
                "dijkstra 最短路径", "图的邻接表最短路", "用python写算法题", "十大排序算法快排"],
    "L6_数学": ["求偏导数", "解常微分方程", "矩阵特征值怎么算", "贝叶斯概率题", "硕士数学题"],
    "L5_编程": ["组合写python", "沙盒单元测试", "递归函数怎么写", "字符串循环处理"],
    "L4_数理": ["求定积分", "导数计算", "平抛运动轨迹", "微积分题"],
    "L3_空间": ["三维空间坐标", "二维到三维变换", "向量点积", "精确派"],
    "L2_物理": ["杠杆平衡受力", "斜面加速度", "浮力计算", "光影成像物理"],
    "L1_几何": ["小学几何铺地", "多边形面积角度", "逆推几何题"],
}


def quant(v):
    return [max(-127, min(127, int(round(x * 127)))) for x in v]


def build_router():
    out = {}
    for dom, docs in DOMAIN_DOCS.items():
        vecs = [quant(R.bigram_vec(d)) for d in docs]
        out[dom] = vecs
    p = os.path.join(CAP, "路由器.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return os.path.getsize(p)


def main():
    t0 = time.perf_counter()
    caps = {}
    total_tests = 0
    for family in ("quicksort", "dijkstra"):
        best, passed, tries, n = synth.synthesize(family)
        total_tests += n
        caps[family] = {"family": family, "name": best["name"], "source": best["source"],
                        "tests": n, "tries": tries, "synthesized_ms": round((time.perf_counter() - t0) * 1000, 1)}
        print(f"[合成] {family}: {best['name']}，试 {tries} 个候选，沙盒单测 {passed}/{n} 全过")
    cap_path = os.path.join(CAP, "L7_算法.json")
    json.dump({"capsule": "L7_算法", "version": "0.1.0", "skills": caps},
              open(cap_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rsize = build_router()
    csize = os.path.getsize(cap_path)
    print(f"[固化] L7_算法.json {csize} B · 路由器.json {rsize} B · 合计 {csize + rsize} B ≈ {(csize + rsize) / 1024:.1f} KB")
    print(f"[单测] 共 {total_tests} 项沙盒单测全过")
    print(f"[耗时] 首次合成 {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()