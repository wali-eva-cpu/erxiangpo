"""组合式 AST 程序合成：枚举模板槽位 → AST 校验 → 沙盒压测 → 固化胶囊。

没有模板提示词、没有大模型；候选全由小语法槽位组合，靠单测裁判筛选。
"""
import ast
import heapq
import random
from .sandbox import compile_safe, run_code, SandboxError

# ---------------- 快排候选：按槽位组合 ----------------
QS_TMPL = '''def quick_sort(x):
    if len(x) <= 1:
        return x
    p = x[{pivot}]
    left = [v for v in x if v < p]
    mid = [v for v in x if v == p]
    right = [v for v in x if v > p]
    return {order}
'''

QS_ORDERS = [
    "quick_sort(left) + quick_sort(right) + mid",
    "quick_sort(right) + mid + quick_sort(left)",
    "mid + quick_sort(left) + quick_sort(right)",
    "quick_sort(left) + mid + quick_sort(right)",
]


def gen_quicksort_candidates():
    cands = []
    for pivot in ["0", "len(x) // 2", "-1"]:
        for oi, order in enumerate(QS_ORDERS):
            src = QS_TMPL.format(pivot=pivot, order=order)
            cands.append({"name": f"quicksort[pivot={pivot},order={oi}]", "source": src})
    return cands


def qs_tests():
    cases = [([], []), ([1], [1]), ([2, 1, 2, 1], [1, 1, 2, 2]), ([3, -1, 0, 2, -1], [-1, -1, 0, 2, 3]),
             ([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]), ([5, 4, 3, 2, 1], [1, 2, 3, 4, 5]),
             ([7, 7, 7, 7], [7, 7, 7, 7]), ([0], [0]), ([2, 1], [1, 2]), ([1, 2], [1, 2]),
             ([10, 9, 8, 7, 6, 5, 4, 3, 2, 1], list(range(1, 11))),
             ([-5, -10, 0, 5, 10], [-10, -5, 0, 5, 10]), ([3, 1, 3, 1, 3], [1, 1, 3, 3, 3]),
             ([100, 50, 25, 12, 6], [6, 12, 25, 50, 100]), ([9, 8, 7, 1, 1, 0], [0, 1, 1, 7, 8, 9]),
             ([4, 2, 5, 2, 8, 1], [1, 2, 2, 4, 5, 8]), ([1] * 20, [1] * 20),
             ([2, 3, 2, 3, 2], [2, 2, 2, 3, 3]), ([0, -0, 0], [0, 0, 0]),
             ([-1, -2, -3], [-3, -2, -1]), ([5, 3, 8, 1, 9, 2, 7], [1, 2, 3, 5, 7, 8, 9]),
             (list(range(30)), list(range(30))), (list(range(30, 0, -1)), list(range(1, 31))),
             ([i % 7 for i in range(40)], sorted(i % 7 for i in range(40)))]
    rnd = random.Random(20261225)
    cases.append(([rnd.randint(-50, 50) for _ in range(120)], None))
    return cases


# ---------------- 最短路径候选：按槽位组合 ----------------
DJ_TMPL = '''def dijkstra(graph, start):
    INF = float("inf")
    dist = {{n: INF for n in graph}}
    if start not in dist:
        return dist
    dist[start] = 0
    visited = set()
    while len(visited) < len(dist):
        u = None
        for n in dist:
            if n not in visited and (u is None or dist[n] {pick} dist[u]):
                u = n
        if u is None or dist[u] == INF:
            break
        visited = visited | {{u}}
        for v, w in graph[u]:
            if dist[u] + w {relax} (dist[v] if v in dist else INF):
                dist[v] = dist[u] + w
    return dist
'''


def gen_dijkstra_candidates():
    cands = []
    for pick in ["<", "<="]:
        for relax in ["<", "<="]:
            cands.append({"name": f"dijkstra[pick={pick},relax={relax}]", "source": DJ_TMPL.format(pick=pick, relax=relax)})
    return cands


def dijkstra_tests():
    cases = []

    def add(g, s, expect):
        cases.append((g, s, expect))

    add({"A": []}, "A", {"A": 0})
    add({"A": [("B", 1)], "B": []}, "A", {"A": 0, "B": 1})
    add({"A": [("B", 1), ("C", 4)], "B": [("C", 2), ("D", 5)], "C": [("D", 1)], "D": []}, "A", {"A": 0, "B": 1, "C": 3, "D": 4})
    add({"A": [("B", 2)], "B": [], "C": []}, "A", {"A": 0, "B": 2, "C": float("inf")})
    add({"A": [("B", 0)], "B": [("C", 0)], "C": []}, "A", {"A": 0, "B": 0, "C": 0})
    add({"A": [("B", 3), ("B", 1)], "B": []}, "A", {"A": 0, "B": 1})
    add({"A": [("B", 1)], "B": [("A", 2)]}, "B", {"A": 2, "B": 0})
    add({"S": [("A", 7), ("B", 2)], "A": [("T", 1)], "B": [("A", 3), ("T", 9)], "T": []}, "S", {"S": 0, "A": 5, "B": 2, "T": 6})
    add({"X": [("Y", 10)], "Y": [("Z", 1)], "Z": []}, "X", {"X": 0, "Y": 10, "Z": 11})
    add({"1": [("2", 4), ("3", 1)], "2": [("4", 1)], "3": [("2", 2), ("4", 5)], "4": []}, "1", {"1": 0, "2": 3, "3": 1, "4": 4})
    add({"A": [("B", 100)], "B": [("C", 1)], "C": [("D", 1)], "D": []}, "A", {"A": 0, "B": 100, "C": 101, "D": 102})
    add({"A": [], "B": []}, "A", {"A": 0, "B": float("inf")})
    add({"N0": [("N1", 1)], "N1": [("N2", 1)], "N2": [("N3", 1)], "N3": []}, "N0", {"N0": 0, "N1": 1, "N2": 2, "N3": 3})
    add({"A": [("B", 5), ("C", 2)], "B": [("C", 1)], "C": [("B", 1)], "D": []}, "A", {"A": 0, "B": 3, "C": 2, "D": float("inf")})
    add({"A": [("B", 2), ("C", 10)], "B": [("C", 3)], "C": []}, "A", {"A": 0, "B": 2, "C": 5})
    add({"A": [("B", 1), ("C", 1)], "B": [("D", 1)], "C": [("D", 1)], "D": []}, "A", {"A": 0, "B": 1, "C": 1, "D": 2})
    add({"A": [("D", 1)], "D": [("B", 1)], "B": [("C", 1)], "C": []}, "A", {"A": 0, "B": 2, "C": 3, "D": 1})
    add({"A": [("B", 0), ("C", 0)], "B": [("C", 0)], "C": []}, "A", {"A": 0, "B": 0, "C": 0})
    add({"P": [("Q", 3)], "Q": [("R", 3)], "R": [("S", 3)], "S": []}, "P", {"P": 0, "Q": 3, "R": 6, "S": 9})
    add({"A": [("B", 10), ("C", 1)], "C": [("B", 1)], "B": []}, "A", {"A": 0, "B": 2, "C": 1})
    add({"A": [("B", 1), ("B", 3), ("B", 2)], "B": []}, "A", {"A": 0, "B": 1})
    add({"Z": [("Y", 1)], "Y": [("X", 1)], "X": []}, "Z", {"Z": 0, "Y": 1, "X": 2})
    add({"A": [("B", 4)], "B": [("C", 2)], "C": [("D", 1)], "D": [], "E": []}, "A", {"A": 0, "B": 4, "C": 6, "D": 7, "E": float("inf")})
    add({"M": [("N", 2), ("O", 3)], "N": [("O", 1)], "O": [("P", 2)], "P": []}, "M", {"M": 0, "N": 2, "O": 3, "P": 5})
    return cases


def check_quicksort(fn, cases):
    for i, (inp, expect) in enumerate(cases):
        got = fn(inp)
        want = sorted(inp) if expect is None else expect
        if got != want or sorted(got) != sorted(inp):
            return False, i
    return True, None


def _ref_dijkstra(graph, start):
    inf = float("inf")
    dist = {n: inf for n in graph}
    dist[start] = 0
    for _ in range(len(graph)):
        changed = False
        for u in graph:
            if dist[u] == inf:
                continue
            for v, w in graph[u]:
                if u in dist and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    changed = True
        if not changed:
            break
    return dist


def check_dijkstra(fn, cases):
    for i, (g, s, expect) in enumerate(cases):
        got = fn(g, s)
        want = _ref_dijkstra(g, s)
        if set(got.keys()) != set(g.keys()):
            return False, i
        for k in want:
            a, b = got[k], want[k]
            if isinstance(a, float) and isinstance(b, float) and a == float("inf") and b == float("inf"):
                continue
            if abs(a - b) > 1e-9:
                return False, i
    return True, None


def synthesize(family: str):
    """返回 (最优候选, 通过数, 试过数, 单测数)"""
    if family == "quicksort":
        cands, cases, checker, fname = gen_quicksort_candidates(), qs_tests(), check_quicksort, "quick_sort"
    elif family == "dijkstra":
        cands, cases, checker, fname = gen_dijkstra_candidates(), dijkstra_tests(), check_dijkstra, "dijkstra"
    else:
        raise ValueError(family)
    for idx, c in enumerate(cands):
        try:
            code = compile_safe(c["source"])
            # 逐题沙盒跑，统计通过；全过才固化
            ok, bad = checker(lambda *a, _c=code, _n=fname: run_code(_c, _n, a), cases)
            if ok:
                return {**c, "tests": len(cases), "tries": idx + 1}, len(cases), idx + 1, len(cases)
        except SandboxError:
            continue
    raise RuntimeError("没有候选通过沙盒单测")