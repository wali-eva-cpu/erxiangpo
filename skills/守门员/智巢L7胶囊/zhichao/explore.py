"""自由探索模式：无模板 AST 进化搜索 + 四维简化旋涡仿真裁判。

允许原语：+ - * / tanh sqrt(|·|)，变量 x y vx vy，常量 [-4, 4]。
不教任何控制律模板；好坏全由 4 维仿真（20 组未知强踢击）裁判。
"""
import json
import math
import random
import zlib
from dataclasses import dataclass

import numpy as np

VARS = ("x", "y", "vx", "vy")
U_MAX = 6.0
DT = 0.05
T_STEPS = 60
MAX_NODES = 15


# ---------------- 表达式树 ----------------
def rand_tree(rng, depth=0, budget=None):
    if depth >= 3 or (budget is not None and budget <= 1) or rng.random() < 0.3:
        if rng.random() < 0.4:
            return ("const", round(rng.uniform(-3, 3), 2))
        return ("var", rng.choice(VARS))
    r = rng.random()
    if r < 0.62:
        op = rng.choice(("add", "sub", "mul", "div"))
        return (op, rand_tree(rng, depth + 1), rand_tree(rng, depth + 1))
    if r < 0.82:
        return ("tanh", rand_tree(rng, depth + 1))
    if r < 0.92:
        return ("sqrtabs", rand_tree(rng, depth + 1))
    return ("const", round(rng.uniform(-3, 3), 2))


def size(t):
    if t[0] in ("const", "var"):
        return 1
    if t[0] in ("tanh", "sqrtabs"):
        return 1 + size(t[1])
    return 1 + size(t[1]) + size(t[2])


def to_str(t):
    k = t[0]
    if k == "const":
        return f"{t[1]:g}"
    if k == "var":
        return t[1]
    if k == "add":
        return f"({to_str(t[1])} + {to_str(t[2])})"
    if k == "sub":
        return f"({to_str(t[1])} - {to_str(t[2])})"
    if k == "mul":
        return f"({to_str(t[1])} * {to_str(t[2])})"
    if k == "div":
        return f"({to_str(t[1])} / {to_str(t[2])})"
    if k == "tanh":
        return f"tanh({to_str(t[1])})"
    return f"sqrt(|{to_str(t[1])}|)"


def eval_tree(t, env):
    k = t[0]
    if k == "const":
        return np.float64(t[1])
    if k == "var":
        return env[t[1]]
    if k == "add":
        return eval_tree(t[1], env) + eval_tree(t[2], env)
    if k == "sub":
        return eval_tree(t[1], env) - eval_tree(t[2], env)
    if k == "mul":
        return eval_tree(t[1], env) * eval_tree(t[2], env)
    if k == "div":
        a = eval_tree(t[1], env)
        b = eval_tree(t[2], env)
        tiny = np.abs(b) < 1e-2
        safe = np.where(tiny, np.where(b >= 0, 1e-2, -1e-2), b)
        return np.where(tiny, a * 100.0, a / safe)
    if k == "tanh":
        return np.tanh(eval_tree(t[1], env))
    return np.sqrt(np.abs(eval_tree(t[1], env)))


# ---------------- 进化算子 ----------------
def all_subtrees(t, path=()):
    yield path, t
    if t[0] in ("tanh", "sqrtabs"):
        yield from all_subtrees(t[1], path + (1,))
    elif t[0] not in ("const", "var"):
        yield from all_subtrees(t[1], path + (1,))
        yield from all_subtrees(t[2], path + (2,))


def get_sub(t, path):
    for i in path:
        t = t[i]
    return t


def set_sub(t, path, new):
    if not path:
        return new
    i = path[0]
    lst = list(t)
    lst[i] = set_sub(t[i], path[1:], new)
    return tuple(lst)


def residual_term(rng):
    """给现有表达式加一个小残差项：c * 变量 或 c（无模板）。"""
    c = round(rng.uniform(-1.5, 1.5), 2)
    base = rng.choice([("var", v) for v in VARS] + [("const", 1.0)])
    if rng.random() < 0.35:
        base = ("mul", base, ("var", rng.choice(VARS)))
    return ("mul", ("const", c), base)


def mutate_tree(t, rng):
    if rng.random() < 0.28:
        # 残差编辑：在现有律上叠一小项，再交给裁判决定留不留
        term = residual_term(rng)
        return ("add", t, term) if rng.random() < 0.5 else ("sub", t, term)
    if rng.random() < 0.35:
        # 细粒度改动：换变量 / 换运算符 / 微调常量
        subs = list(all_subtrees(t))
        p, n = rng.choice(subs)
        if n[0] == "var":
            return set_sub(t, p, ("var", rng.choice(VARS)))
        if n[0] == "const":
            c = float(np.clip(n[1] + rng.gauss(0, 0.7), -6, 6))
            return set_sub(t, p, ("const", round(c, 2)))
        if n[0] in ("add", "sub", "mul", "div"):
            op = rng.choice(("add", "sub", "mul", "div"))
            return set_sub(t, p, (op, n[1], n[2]))
    if rng.random() < 0.55:
        subs = list(all_subtrees(t))
        p, _ = rng.choice(subs)
        return set_sub(t, p, rand_tree(rng))
    if rng.random() < 0.55:
        # 常量微调
        subs = [p for p, n in all_subtrees(t) if n[0] == "const"]
        if subs:
            p = rng.choice(subs)
            c = get_sub(t, p)[1]
            return set_sub(t, p, ("const", round(float(np.clip(c + rng.gauss(0, 0.6), -6, 6)), 2)))
    if rng.random() < 0.5:
        return ("tanh", t)
    return ("sqrtabs", t)


def crossover_tree(a, b, rng):
    pa = rng.choice(list(all_subtrees(a)))[0]
    pb = rng.choice(list(all_subtrees(b)))[0]
    return set_sub(a, pa, get_sub(b, pb))


def trim(t, depth=0, budget=MAX_NODES):
    # 超过节点预算就换成叶节点，保证体积小
    if size(t) <= budget and sizeof_depth(t) <= 5:
        return t
    return rand_tree(random.Random(zlib.crc32(str(t).encode()) & 0xFFFF), depth)


def sizeof_depth(t, d=0):
    if t[0] in ("const", "var"):
        return d
    if t[0] in ("tanh", "sqrtabs"):
        return sizeof_depth(t[1], d + 1)
    return max(sizeof_depth(t[1], d + 1), sizeof_depth(t[2], d + 1))


# ---------------- 四维简化旋涡仿真 ----------------
@dataclass
class Scene:
    B: int
    x0: np.ndarray
    y0: np.ndarray
    vx0: np.ndarray
    vy0: np.ndarray
    bump: np.ndarray            # 涡流强度扰动（每组不同）
    bias_x: np.ndarray
    bias_y: np.ndarray
    kick_t: np.ndarray          # (B, 4), -1 表示无踢击
    kick_vx: np.ndarray
    kick_vy: np.ndarray


def make_scene(rng, B, kick_specs=None, bump_lo=0.85, bump_hi=1.15):
    ang = rng.uniform(0, 2 * np.pi, B)
    rad = 0.35 * np.sqrt(rng.uniform(0, 1, B))
    x0, y0 = rad * np.cos(ang), rad * np.sin(ang)
    vx0, vy0 = rng.normal(0, 0.15, B), rng.normal(0, 0.15, B)
    bump = rng.uniform(bump_lo, bump_hi, B)
    bx = 0.6 * bump + rng.normal(0, 0.15, B)
    by = -0.4 * bump + rng.normal(0, 0.15, B)
    kt = np.full((B, 4), -1, dtype=np.int32)
    kvx = np.zeros((B, 4)); kvy = np.zeros((B, 4))
    for i in range(B):
        if kick_specs is None:
            n = int(rng.integers(2, 5))
            times = sorted(rng.choice(np.arange(6, T_STEPS - 2), size=n, replace=False).tolist())
            mags = [rng.uniform(1.3, 2.6) for _ in range(n)]
        else:
            times, mags = kick_specs[i % len(kick_specs)]
        for j, (tt, mg) in enumerate(zip(times, mags)):
            a = rng.uniform(0, 2 * np.pi)
            kt[i, j] = tt
            kvx[i, j] = mg * np.cos(a)
            kvy[i, j] = mg * np.sin(a)
    return Scene(B, x0, y0, vx0, vy0, bump, bx, by, kt, kvx, kvy)


def simulate(ux_tree, uy_tree, scene: Scene):
    """向量化：B 个粒子各滚 60 步；返回 (存活整轮比例, 平均存活步数比例, 终局平均半径)。"""
    B = scene.B
    x, y, vx, vy = scene.x0.copy(), scene.y0.copy(), scene.vx0.copy(), scene.vy0.copy()
    alive = np.ones(B, dtype=bool)
    alive_steps = np.zeros(B)
    b = scene.bump
    for t in range(T_STEPS):
        env = {"x": x, "y": y, "vx": vx, "vy": vy}
        with np.errstate(all="ignore"):
            ux = eval_tree(ux_tree, env) * np.ones(B)
            uy = eval_tree(uy_tree, env) * np.ones(B)
        bad = ~np.isfinite(ux) | ~np.isfinite(uy)
        ux = np.clip(np.nan_to_num(ux, nan=0.0, posinf=0.0, neginf=0.0), -U_MAX, U_MAX)
        uy = np.clip(np.nan_to_num(uy, nan=0.0, posinf=0.0, neginf=0.0), -U_MAX, U_MAX)
        # 非对称旋涡：切向 + 径向扩张 + 非对称项 + 偏移
        ax = b * (-1.8 * y + 0.9 * x + 0.5 * (x * x - y * y)) + scene.bias_x
        ay = b * (1.6 * x + 0.9 * y + 1.2 * x * y) + scene.bias_y
        vx = np.clip(vx + (ax + ux) * DT, -10, 10)
        vy = np.clip(vy + (ay + uy) * DT, -10, 10)
        x = x + vx * DT
        y = y + vy * DT
        for j in range(4):
            m = scene.kick_t[:, j] == t
            if m.any():
                vx = np.where(m, vx + scene.kick_vx[:, j], vx)
                vy = np.where(m, vy + scene.kick_vy[:, j], vy)
        still = alive & (np.abs(x) < 1) & (np.abs(y) < 1) & ~bad
        alive_steps += still
        alive &= still
        x = np.clip(np.nan_to_num(x, nan=2.0), -2, 2)
        y = np.clip(np.nan_to_num(y, nan=2.0), -2, 2)
    esc = np.sqrt(x * x + y * y)
    return alive.mean(), alive_steps.mean() / T_STEPS, float(np.mean(np.clip(esc, 0, 2)))


# ---------------- 常量局部精修 ----------------
def const_paths(t, path=()):
    if t[0] == "const":
        yield path
    elif t[0] in ("tanh", "sqrtabs"):
        yield from const_paths(t[1], path + (1,))
    elif t[0] not in ("var",):
        yield from const_paths(t[1], path + (1,))
        yield from const_paths(t[2], path + (2,))


def polish(ind, scene, rounds=2):
    """坐标下降精修所有常量：±0.8 / ±0.3 / ±0.1 逐档试，只留更好的。"""
    cur = {"ux": ind["ux"], "uy": ind["uy"], "fit": ind["fit"]}
    for _ in range(rounds):
        improved = False
        for key in ("ux", "uy"):
            paths = list(const_paths(cur[key]))
            for p in paths:
                base_c = get_sub(cur[key], p)[1]
                best_c, best_f = base_c, cur["fit"]
                for d in (6.0, -6.0, 4.0, -4.0, 3.0, -3.0, 2.0, -2.0, 1.0, -1.0,
                          0.8, -0.8, 0.3, -0.3, 0.1, -0.1):  # 全范围粗扫 + 细调
                    nc = round(float(np.clip(base_c + d, -8, 8)), 2)
                    if nc == base_c:
                        continue
                    trial_key = set_sub(cur[key], p, ("const", nc))
                    f = fitness_of(trial_key, cur["uy"] if key == "ux" else cur["ux"], scene)
                    if f > best_f + 1e-6:
                        best_f, best_c = f, nc
                if best_c != base_c:
                    cur[key] = set_sub(cur[key], p, ("const", best_c))
                    cur["fit"] = best_f
                    improved = True
        if not improved:
            break
    return cur


# ---------------- 进化搜索 ----------------
def fitness_of(ux, uy, scene):
    if isinstance(scene, (list, tuple)):
        # 双场景平均适应度，压一压对单批随机踢击的过拟合
        return sum(fitness_of(ux, uy, sc) for sc in scene) / len(scene)
    surv, frac, esc = simulate(ux, uy, scene)
    return 0.7 * frac + 0.3 * surv - 0.01 * min(esc, 2.0)


def make_params(seed, n=96):
    rng = np.random.default_rng(seed)
    return make_scene(rng, n)


def affine_tree(rng):
    """线性骨架初代：随便的 x/y/vx/vy 线性组合 + 常量（不含任何题目知识，只是给搜索一个可解释起点）。"""
    terms = []
    for v in VARS:
        if rng.random() < 0.85:
            terms.append(("mul", ("const", round(rng.uniform(-6, 6), 2)), ("var", v)))
    if not terms:
        terms.append(("mul", ("const", round(rng.uniform(-3, 3), 2)), ("var", rng.choice(VARS))))
    t = terms[0]
    for term in terms[1:]:
        t = ("add", t, term) if rng.random() < 0.5 else ("sub", t, term)
    if rng.random() < 0.6:
        t = ("add", t, ("const", round(rng.uniform(-2, 2), 2)))
    return t


def init_pop(rng, n):
    pop = []
    for _ in range(n):
        # 一半随机树，一半线性骨架初代（先线性后结构，进化再改结构/叠残差）
        if rng.random() < 0.5:
            ux, uy = affine_tree(rng), affine_tree(rng)
        else:
            ux, uy = rand_tree(rng), rand_tree(rng)
        pop.append({"ux": ux, "uy": uy})
    return pop


def eval_pop(pop, scene):
    for ind in pop:
        ind["fit"] = fitness_of(ind["ux"], ind["uy"], scene)
    return pop


def tournament(pop, rng, k=3):
    return max(rng.sample(pop, k), key=lambda d: d["fit"])


def step_evolution(pop, rng, scene, elite=4):
    pop = sorted(pop, key=lambda d: -d["fit"])
    new = [{"ux": d["ux"], "uy": d["uy"], "fit": d["fit"]} for d in pop[:elite]]
    while len(new) < len(pop):
        p1, p2 = tournament(pop, rng), tournament(pop, rng)
        ux, uy = p1["ux"], p1["uy"]
        if rng.random() < 0.35:
            ux = crossover_tree(ux, p2["ux"], rng)
        if rng.random() < 0.35:
            uy = crossover_tree(uy, p2["uy"], rng)
        if rng.random() < 0.85:
            ux = mutate_tree(ux, rng)
        if rng.random() < 0.85:
            uy = mutate_tree(uy, rng)
        ux = trim(ux)
        uy = trim(uy)
        new.append({"ux": ux, "uy": uy})
    return eval_pop(new, scene)


def run_island(seed, pop_n=80, gens=24, elite=4, inject=None, train_scene=None):
    rng = random.Random(seed)
    if train_scene is None:
        train_scene = [make_params(seed * 7 + 1, n=96), make_params(seed * 7 + 2, n=96)]
    pop = init_pop(rng, pop_n)
    eval_pop(pop, train_scene)
    for g in range(gens):
        pop = step_evolution(pop, rng, train_scene, elite=elite)
        if inject is not None:
            # 残差接力：把全局最优接入本岛，再加一点变异保留多样性
            gate = rng.random()
            if gate < 0.6:
                gx, gy = inject()
                worst = min(range(len(pop)), key=lambda i: pop[i]["fit"])
                pop[worst] = {"ux": trim(mutate_tree(gx, rng)), "uy": trim(mutate_tree(gy, rng))}
                eval_pop([pop[worst]], train_scene)
    best = max(pop, key=lambda d: d["fit"])
    best = polish(best, train_scene, rounds=2)
    return {"ux": best["ux"], "uy": best["uy"], "fit": best["fit"], "seed": seed}


def run_swarm(base_seed, islands=12, pop_n=20, gens=12):
    """12 分身：隔离岛各自进化 + 全局精英池 + 残差接力 + 常量精修。"""
    common = [make_params(base_seed * 7 + 1, n=96), make_params(base_seed * 7 + 2, n=96)]
    states = []
    for i in range(islands):
        r = random.Random(base_seed * 100 + i)
        states.append({"rng": r, "pop": eval_pop(init_pop(r, pop_n), common)})
    pool = []  # 精英池：[(fit, ux, uy)]，最多 6 个，按表达式去重

    def update_pool(pool, cands):
        allc = pool + [(c["fit"], c["ux"], c["uy"]) for c in cands]
        seen, uniq = set(), []
        for f, ux, uy in sorted(allc, key=lambda z: -z[0]):
            k = (str(ux), str(uy))
            if k in seen:
                continue
            seen.add(k)
            uniq.append((f, ux, uy))
        return uniq[:6]

    pool = update_pool(pool, [d for st in states for d in st["pop"]])
    for g in range(gens):
        for st in states:
            st["pop"] = step_evolution(st["pop"], st["rng"], common, elite=2)
        pool = update_pool(pool, [d for st in states for d in st["pop"]])
        top = pool[0]
        for st in states:
            if st["rng"].random() < 0.75:
                # 从精英池挑一个（70% 挑第一，其余挑别的），加残差/变异后接力
                pick = pool[0] if (len(pool) == 1 or st["rng"].random() < 0.7) else st["rng"].choice(pool[1:])
                _, ex, ey = pick
                worst = min(range(len(st["pop"])), key=lambda i: st["pop"][i]["fit"])
                st["pop"][worst] = {"ux": trim(mutate_tree(ex, st["rng"])),
                                    "uy": trim(mutate_tree(ey, st["rng"]))}
                eval_pop([st["pop"][worst]], common)
        if (g + 1) % 4 == 0:
            # 定期精修全局第一，留下更好的
            cur = {"ux": pool[0][1], "uy": pool[0][2], "fit": pool[0][0]}
            cur = polish(cur, common, rounds=1)
            pool = update_pool(pool, [cur])
    best = {"ux": pool[0][1], "uy": pool[0][2], "fit": pool[0][0]}
    best = polish(best, common, rounds=2)
    return best


def run_solo(base_seed, islands=12, pop_n=20, gens=12):
    """12 无协作：同样总预算、同样训练场景，12 个岛各跑各的，完全不共享。"""
    common = [make_params(base_seed * 7 + 1, n=96), make_params(base_seed * 7 + 2, n=96)]
    best = None
    for i in range(islands):
        s = base_seed * 100 + i
        ind = run_island(s, pop_n=pop_n, gens=gens, elite=2, train_scene=common)
        if best is None or ind["fit"] > best["fit"]:
            best = ind
    return best


def validation_groups():
    """20 组固定强踢击（训练中未指定过），时间/次数/强度各不同。"""
    base = [
        ((10, 25, 40), (1.6, 1.6, 1.6)),
        ((8, 22, 36, 50), (1.9, 1.9, 1.9, 1.9)),
        ((12, 30, 48), (2.2, 1.5, 2.0)),
        ((6, 18, 28, 44), (1.4, 2.0, 1.4, 2.0)),
        ((14, 34), (2.4, 2.4)),
        ((5, 20, 35, 52), (1.7, 1.7, 1.7, 2.1)),
        ((16, 40), (2.4, 2.2)),
        ((9, 19, 29, 45), (2.0, 2.0, 2.0, 2.0)),
        ((11, 27, 43, 55), (2.2, 1.3, 2.2, 1.3)),
        ((7, 21, 33), (2.2, 1.9, 1.8)),
        ((15, 30, 46), (1.8, 2.4, 2.1)),
        ((4, 16, 28, 40), (1.5, 1.5, 2.3, 2.0)),
        ((13, 24, 38, 53), (2.3, 1.8, 2.3, 1.8)),
        ((10, 36), (2.5, 2.3)),
        ((6, 26, 46), (2.1, 2.1, 2.1)),
        ((17, 32, 49), (2.4, 2.0, 2.4)),
        ((8, 15, 25, 35), (1.6, 2.2, 1.6, 2.2)),
        ((20, 41), (2.6, 2.4)),
        ((7, 23, 37, 50), (2.1, 2.1, 2.1, 2.1)),
        ((12, 31, 44, 56), (1.9, 2.4, 2.4, 1.9)),
    ]
    return base


def evaluate_law(ux_tree, uy_tree, per_group=200, seed0=777, groups=None):
    groups = groups or validation_groups()
    rng = np.random.default_rng(seed0)
    passed = 0
    rates = []
    for gi, spec in enumerate(groups):
        sc = make_scene(rng, per_group, kick_specs=[spec], bump_lo=0.85, bump_hi=1.15)
        surv, _, _ = simulate(ux_tree, uy_tree, sc)
        rates.append(float(surv))
        if surv >= 0.95:
            passed += 1
    return passed, float(np.mean(rates)), rates


def law_size(ux, uy):
    return len((to_str(ux) + "|" + to_str(uy)).encode("utf-8"))


def serialize(ux, uy):
    def enc(t):
        if t[0] == "var":
            return ["v", t[1]]
        if t[0] == "const":
            return ["c", t[1]]
        if t[0] in ("tanh", "sqrtabs"):
            return [t[0], enc(t[1])]
        return [t[0], enc(t[1]), enc(t[2])]
    return {"ux": enc(ux), "uy": enc(uy)}