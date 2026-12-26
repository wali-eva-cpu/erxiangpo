"""智巢 Z-Hive 复刻原型：路由器 + 流形熟悉度拒答 + 胶囊调度。"""
import json
import math
import os
import time

DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP_DIR = os.path.join(DIR, "胶囊")

# 已教概念词表（按领域）。长词优先匹配，未覆盖的字算陌生概念。
CONCEPTS = {
    "L7_算法": [
        "快速排序", "快排", "quicksort", "排序", "迪杰斯特拉", "最短路径", "dijkstra",
        "图", "节点", "边", "权重", "有向图", "无向图", "邻接表", "路径",
        "python", "代码", "函数", "算法", "列表", "数组",
    ],
    "L6_数学": ["偏导", "偏导数", "微分方程", "ODE", "特征值", "贝叶斯", "矩阵", "概率"],
    "L5_编程": ["组合", "写代码", "沙盒", "单元测试", "字符串", "循环", "递归"],
    "L4_数理": ["导数", "定积分", "平抛", "积分", "极限"],
    "L3_空间": ["三维", "二维", "一维", "空间", "坐标", "向量"],
    "L2_物理": ["杠杆", "斜面", "浮力", "光影", "物理", "受力"],
    "L1_几何": ["几何", "铺地", "多边形", "逆推", "面积", "角度", "几何图形", "图形", "什么形状", "什么图形", "看图", "这张图", "图片", "圆形", "正方形", "长方形", "三角形", "椭圆", "五角星"],
}

# 每个领域对应的已知可答技能（只有已固化的胶囊才算“会”）
SKILLS = {
    "L7_算法": {"quicksort": ["快速排序", "快排", "quicksort"], "dijkstra": ["迪杰斯特拉", "最短路径", "dijkstra"]},
    "L1_几何": {"shape": ["什么图形", "什么形状", "看图", "这张图", "图里是什么", "识别图形", "什么形", "图片里"]},
}

STOP = ["请", "帮我", "用", "写", "一个", "一下", "的", "算法", "代码", "实现", "给我", "怎么", "如何", "？", "?", "，", ",", "。", " ", "\n"]


def _norm(s: str) -> str:
    return s.lower().strip()


def load_prototypes():
    p = os.path.join(CAP_DIR, "路由器.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def segment_coverage(q: str):
    """贪心最长匹配：返回 (已覆盖字数, 总有效字数, 命中词, 陌生片段)。"""
    q = _norm(q)
    for w in STOP:
        q = q.replace(w, " ")
    total = 0
    covered = 0
    hits = []
    unknown = []
    vocab = sorted({w for ws in CONCEPTS.values() for w in ws}, key=len, reverse=True)
    for chunk in q.split():
        i = 0
        buf = ""
        while i < len(chunk):
            m = None
            for w in vocab:
                if chunk.startswith(w, i):
                    m = w
                    break
            if m:
                if buf:
                    unknown.append(buf)
                    buf = ""
                covered += len(m)
                total += len(m)
                hits.append(m)
                i += len(m)
            else:
                buf += chunk[i]
                total += 1
                i += 1
        if buf:
            unknown.append(buf)
    return covered, total, hits, unknown


def bigram_vec(s: str):
    q = _norm(s)
    for w in STOP:
        q = q.replace(w, "")
    q = "".join(q.split())
    grams = [q[i:i + 2] for i in range(max(0, len(q) - 1))] or [q]
    dim = 64
    v = [0.0] * dim
    for g in grams:
        h = 0
        for ch in g:
            h = (h * 131 + ord(ch)) & 0xFFFFFFFF
        v[h % dim] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def route(query: str):
    """返回 dict: domain, skill, familiarity, unknown_ratio, reason, ms"""
    t0 = time.perf_counter()
    cov, total, hits, unknown = segment_coverage(query)
    coverage = cov / total if total else 0.0
    prototypes = load_prototypes()
    qv = bigram_vec(query)
    best_dom, best_sim = None, -1.0
    for dom, vecs in prototypes.items():
        for pv in vecs:
            # 反量化：int8 -> float / 127
            s = cosine(qv, [x / 127.0 for x in pv])
            if s > best_sim:
                best_sim, best_dom = s, dom
    familiarity = round(0.6 * coverage + 0.4 * max(best_sim, 0.0), 3)
    unknown_ratio = round(1.0 - coverage, 3) if total else 1.0
    res = {"domain": None, "skill": None, "familiarity": familiarity, "unknown_ratio": unknown_ratio,
           "hits": hits, "unknown": unknown, "reason": "", "ms": 0.0}

    # 1) 概念覆盖不够 → 流形越界，诚实拒答（零违禁词黑名单）
    if not total or coverage < 0.55:
        res["reason"] = f"流形越界（熟悉度 {familiarity}，陌生概念比 {unknown_ratio:.0%}）→ 没学过，拒绝瞎编"
        res["ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return res

    # 2) 选领域
    domain = best_dom if best_sim > 0.25 else None
    # 用命中词再校正归属
    if hits:
        # 命中词按字数投票，避免“图形”被 L7 的单字“图”抢走
        best_dom, best_score = None, 0
        for dom, words in CONCEPTS.items():
            score = sum(len(h) for h in hits if h in words)
            if score > best_score:
                best_dom, best_score = dom, score
        if best_dom is not None:
            domain = best_dom
    if domain is None:
        res["reason"] = "没有匹配到已学的领域 → 拒绝瞎编"
        res["ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return res
    res["domain"] = domain

    # 3) 领域里有这个词但没教过对应胶囊 → 诚实说不会
    skill = None
    for sk, kws in SKILLS.get(domain, {}).items():
        if any(k in _norm(query) for k in kws):
            skill = sk
            break
    if skill is None:
        res["reason"] = f"属 {domain} 域，但这个算法还没教过 → 拒绝硬凑答案"
        res["ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return res
    res["skill"] = skill
    res["reason"] = "命中已固化胶囊"
    res["ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return res