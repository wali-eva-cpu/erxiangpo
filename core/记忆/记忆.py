#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""记忆.py — 四层长期记忆（二向箔 / self-running-agent）

四层：
  l0 原话    memory/l0_raw.jsonl     当天听到/说过的原话
  l1 事实    memory/l1_facts.jsonl   从原话里提炼的短事实
  l2 摘要    memory/l2_digest.jsonl  每天一段收口摘要
  l3 画像    memory/l3_profile.json  长期偏好/身份（人读）

用法：
  python3 记忆.py 记 <层> "内容" [--源 来源] [--有效 YYYY-MM-DD]   # 层：原话 | 事实 | 摘要 | 画像
  python3 记忆.py 搜 "关键词" [条数]    # 字面 + 向量余弦混合打分，返回最高几条（跳过过期），每条带出处
  python3 记忆.py 问 "问题" [条数]      # 答问带出处：编号列出命中记忆 + 文件:行号（抄 WeKnora 的引用）
  python3 记忆.py 改 <层> <行号> "内容"  # 改一条记忆，旧版本进 memory/块历史.jsonl（可 diff、可回滚）
  python3 记忆.py 摘要                 # 把当天的原话收成一条 l2 摘要
  python3 记忆.py 列 [层]              # 看某一层最近几条
  python3 记忆.py 忘 "关键词"           # 忘掉含关键词的记忆（写错/不该记的）
  python3 记忆.py 清理                 # 清掉已过有效期的记忆
每条记忆可带 来源(src) 与 有效期(exp)；过了有效期自动不算数。
零依赖，只用标准库。
"""
import contextlib, hashlib, json, math, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEM = os.path.join(ROOT, "memory")
LAYERS = {
    "原话": "l0_raw.jsonl",
    "事实": "l1_facts.jsonl",
    "摘要": "l2_digest.jsonl",
    "画像": "l3_profile.json",
}


LOCK_WAIT = 5.0
LOCK_STALE = 10.0


@contextlib.contextmanager
def _locked():
    """进程间互斥锁：用 O_EXCL 建锁文件，跨平台、零依赖；超时/陈旧锁自动清理。"""
    os.makedirs(MEM, exist_ok=True)
    lp = os.path.join(MEM, ".mem.lock")
    t0 = time.time()
    fd = None
    while True:
        try:
            fd = os.open(lp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lp) > LOCK_STALE:
                    os.remove(lp); continue
            except FileNotFoundError:
                continue
            if time.time() - t0 > LOCK_WAIT:
                raise TimeoutError("记忆库正被占用，等锁超时")
            time.sleep(0.05)
    try:
        yield
    finally:
        try: os.close(fd)
        except Exception: pass
        try: os.remove(lp)
        except FileNotFoundError: pass


def _append_line(path, line):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())



def _path(layer):
    return os.path.join(MEM, LAYERS[layer])


def add(layer, text, source="", expire="", cites=None):
    os.makedirs(MEM, exist_ok=True)
    rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "text": text}
    if source:
        rec["src"] = source
    if expire:
        rec["exp"] = expire
    if cites:
        rec["cite"] = list(cites)
    with _locked():
        if layer == "画像":
            p = _path(layer)
            prof = {}
            if os.path.exists(p):
                prof = json.load(open(p, encoding="utf-8"))
            prof.setdefault("偏好", []).append(text)
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(prof, f, ensure_ascii=False, indent=1)
                f.flush(); os.fsync(f.fileno())
            os.replace(tmp, p)
        else:
            _append_line(_path(layer), json.dumps(rec, ensure_ascii=False))
    tag = f"（源：{source}）" if source else ""
    ext = f"（有效至 {expire}）" if expire else ""
    print(f"已记入 {layer}：{text[:40]}{tag}{ext}")


def _today():
    return time.strftime("%Y-%m-%d")


def _alive(rec):
    """有效期为空的算长期有效；过了有效期的自动不算数。"""
    exp = rec.get("exp")
    return not exp or exp >= _today()


def _rewrite(layer, keep):
    """按 keep(rec) 过滤重写一层（原子写：tmp + os.replace）。"""
    if layer == "画像":
        p = _path(layer)
        if not os.path.exists(p):
            return 0
        prof = json.load(open(p, encoding="utf-8"))
        old = prof.get("偏好", [])
        new = [v for v in old if keep({"text": v})]
        if len(new) == len(old):
            return 0
        prof["偏好"] = new
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(prof, f, ensure_ascii=False, indent=1)
            f.flush(); os.fsync(f.fileno())
        os.replace(p + ".tmp", p)
        return len(old) - len(new)
    p = _path(layer)
    if not os.path.exists(p):
        return 0
    kept, gone = [], 0
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        if keep(rec):
            kept.append(line)
        else:
            gone += 1
    if gone:
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write("\n".join(kept) + ("\n" if kept else ""))
            f.flush(); os.fsync(f.fileno())
        os.replace(p + ".tmp", p)
    return gone


def forget(keyword):
    """忘掉：把含关键词的记忆从各层删掉。"""
    kw = keyword.strip()
    if not kw:
        print("要给个关键词，我才知道忘什么。")
        return
    total = 0
    with _locked():
        for layer in ("原话", "事实", "摘要", "画像"):
            total += _rewrite(layer, lambda r: kw not in r.get("text", ""))
    print(f"已忘掉含「{kw}」的记忆 {total} 条")


def prune():
    """清理：删掉已过有效期的记忆。"""
    total = 0
    with _locked():
        for layer in ("原话", "事实", "摘要"):
            total += _rewrite(layer, _alive)
    print(f"已清理过期记忆 {total} 条")


def _iter(layer):
    p = _path(layer)
    if not os.path.exists(p):
        return
    if layer == "画像":
        prof = json.load(open(p, encoding="utf-8"))
        for v in prof.get("偏好", []):
            yield {"t": "", "text": v}
        return
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line:
            yield json.loads(line)


def _iter_ln(layer):
    """跟 _iter 一样，但多给出行号（1 起），用来写「出处」。"""
    p = _path(layer)
    if not os.path.exists(p):
        return
    if layer == "画像":
        prof = json.load(open(p, encoding="utf-8"))
        for i, v in enumerate(prof.get("偏好", []), 1):
            yield i, {"t": "", "text": v}
        return
    for ln, line in enumerate(open(p, encoding="utf-8"), 1):
        line = line.strip()
        if line:
            yield ln, json.loads(line)


def _ref(layer, ln):
    return f"{LAYERS[layer]}:{ln}"


def edit(layer, ln, new_text):
    """改一条记忆：旧内容先记进 块历史.jsonl，再原子替换；行号越界就报错。"""
    if layer == "画像":
        print("画像层是整份文件，先别按行改；用 记/忘。")
        return 1
    if not new_text:
        print("新内容不能为空。")
        return 1
    with _locked():
        p = _path(layer)
        if not os.path.exists(p):
            print(f"{layer} 还没有记录。")
            return 1
        lines = open(p, encoding="utf-8").read().splitlines()
        idx = [i for i, l in enumerate(lines) if l.strip()]
        if ln < 1 or ln > len(idx):
            print(f"行号 {ln} 越界（{layer} 有 {len(idx)} 条记录）。")
            return 1
        i = idx[ln - 1]
        old = json.loads(lines[i])
        new = dict(old)
        new["text"] = new_text
        new["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
        hist = os.path.join(MEM, "块历史.jsonl")
        _append_line(hist, json.dumps(
            {"t": new["t"], "layer": layer, "ln": ln, "old": old.get("text", ""), "new": new_text},
            ensure_ascii=False))
        lines[i] = json.dumps(new, ensure_ascii=False)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)
    print(f"已改 {layer} 第 {ln} 行：{old.get('text','')[:30]} → {new_text[:30]}（旧版已存块历史，可用 回滚.py 块比/块回）")
    return 0


DIM = 512  # 字袋向量维度（零依赖：字符 1-gram + 2-gram 哈希装桶）


def vec(text):
    """把一段文字装进 512 维稀疏向量：字符一元组 + 二元组，确定性滚动哈希落桶，L2 归一。
    返回 {桶号: 权重}，只存非零桶（平均每条 ~60 个），比定长 512 列表更快更省。"""
    s = "".join(text.split())
    n = len(s)
    d = {}
    if not n:
        return d
    for ch in s:
        k = ord(ch) % DIM
        d[k] = d.get(k, 0.0) + 1.0
    for i in range(n - 1):
        k = (ord(s[i]) * 131 + ord(s[i + 1]) * 17) % DIM
        d[k] = d.get(k, 0.0) + 1.0
    norm = math.sqrt(sum(x * x for x in d.values())) or 1.0
    return {k: x / norm for k, x in d.items()}


def cosine(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        if len(a) > len(b):
            a, b = b, a
        return sum(v * b.get(k, 0.0) for k, v in a.items())
    return sum(x * y for x, y in zip(a, b))


def search(query, topk=5):
    """混合检索：字面（整词 3 分 + 逐字重叠 2 分）+ 向量余弦（3 分封顶）。
    向量是零依赖的字袋向量，不联网、不装包；日后要更准可换外部 embedding。"""
    q = query.strip()
    if not q:
        return []
    qv = vec(q)
    hits = []
    for layer in ("画像", "事实", "摘要", "原话"):
        for ln, rec in _iter_ln(layer):
            if not _alive(rec):
                continue
            t = rec.get("text", "")
            if not t:
                continue
            score = 0.0
            if q in t:
                score += 3.0
            score += 2.0 * len(set(q) & set(t)) / max(len(set(q)), 1)
            score += 3.0 * cosine(qv, vec(t))
            if score >= 0.5:  # 阈值放宽：字面弱命中也能进候选，排序仍按分数
                hits.append((score, layer, rec.get("t", ""), t, _ref(layer, ln)))
    hits.sort(key=lambda x: -x[0])
    return hits[:topk]


def digest():
    """把今天的原话收成一条 l2 摘要。"""
    today = time.strftime("%Y-%m-%d")
    rows = [(ln, r) for ln, r in _iter_ln("原话") if r.get("t", "").startswith(today)]
    lines = [r["text"] for _, r in rows]
    if not lines:
        print("今天还没有原话，不用收。")
        return
    head = "；".join(l[:40] for l in lines[:3])
    more = f" 等 {len(lines)} 条" if len(lines) > 3 else ""
    add("摘要", f"{today} 共 {len(lines)} 条原话：{head}{more}",
        cites=[_ref("原话", ln) for ln, _ in rows])
    print(f"已收口：{len(lines)} 条原话 → l2 摘要")


def show(layer=None, n=5):
    for L in ([layer] if layer else ["画像", "事实", "摘要", "原话"]):
        for rec in list(_iter(L))[-n:]:
            extra = ""
            if rec.get("src"):
                extra += f" 源:{rec['src']}"
            if rec.get("exp"):
                extra += f" 有效至:{rec['exp']}" + ("" if _alive(rec) else "(过期)")
            print(f"[{L}] {rec.get('t','')} {rec['text'][:60]}{extra}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit()
    c = a[0]
    if c == "记":
        layer = a[1] if len(a) > 1 and a[1] in LAYERS else "原话"
        rest = a[2:] if len(a) > 1 and a[1] in LAYERS else a[1:]
        src, exp, words = "", "", []
        i = 0
        while i < len(rest):
            if rest[i] in ("--源", "--src") and i + 1 < len(rest):
                src = rest[i + 1]; i += 2
            elif rest[i] in ("--有效", "--exp") and i + 1 < len(rest):
                exp = rest[i + 1]; i += 2
            else:
                words.append(rest[i]); i += 1
        add(layer, " ".join(words), source=src, expire=exp)
    elif c == "搜":
        q = a[1] if len(a) > 1 else ""
        for i, (s, L, t, txt, ref) in enumerate(search(q, int(a[2]) if len(a) > 2 else 5), 1):
            print(f"[{i}] {s:.1f} [{L}] {t} {txt[:60]}  出处:{ref}")
    elif c == "问":
        q = a[1] if len(a) > 1 else ""
        hits = search(q, int(a[2]) if len(a) > 2 else 3)
        if not hits:
            print("没查到能引用的记忆。")
            sys.exit(0)
        print(f"问：{q}\n命中 {len(hits)} 条，答话只认下面的出处：")
        for i, (s, L, t, txt, ref) in enumerate(hits, 1):
            print(f"  [{i}] {txt[:80]}  —— 出处 {ref}（{t or '无时间'}）")
    elif c == "改" and len(a) >= 4:
        sys.exit(edit(a[1], int(a[2]), " ".join(a[3:])))
    elif c == "改":
        print("用法：记忆.py 改 <层> <行号> \"新内容\"")
    elif c == "摘要":
        digest()
    elif c == "列":
        show(a[1] if len(a) > 1 else None)
    elif c == "忘":
        forget(" ".join(a[1:]))
    elif c == "清理":
        prune()
    else:
        print(__doc__)