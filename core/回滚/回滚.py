#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# -*- coding: utf-8 -*-
"""回滚.py — 快照与一键回滚（二向箔 / self-running-agent）
用法：
  python3 回滚.py 快照 [说明]     打一份快照（默认打到 .回滚/snapshots/时间戳/）
  python3 回滚.py 列             列出所有快照
  python3 回滚.py 验 [快照名]    对当前正本做校验，看有没有被改坏（不传默认最新快照）
  python3 回滚.py 审 [快照名]    改核心前先审：列出跟最近快照比改过/丢了哪些文件
  python3 回滚.py 看改 [快照名]  看文件级改动（unified diff，跟最近快照比）
  python3 回滚.py 块列 [层]      列某层记忆的块（行号 + 摘要），块行号给 块比/块回 用
  python3 回滚.py 块比 <层> <行号> 看这块改前改后的 diff（对 memory/块历史.jsonl）
  python3 回滚.py 块回 <层> <行号> 只把这块回滚到改前，别的块不动
  python3 回滚.py 回 [快照名]    一键回滚整份（不传默认上一步快照）
  python3 回滚.py 回 <快照> <相对路径>  只回滚单个文件
保留最近 30 份快照。
"""
import difflib, hashlib, json, os, shutil, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, ".回滚")
SNAP = os.path.join(BASE, "snapshots")
KEEP = 30
# 要保护的正本（目录, 要不要按后缀过滤）
SOURCES = [
    (ROOT, True),
]
FILTER_EXT = {".md", ".py", ".json", ".html", ".txt", ".css", ".js", ".ps1", ".sh",
              ".yaml", ".yml", ".csv", ".toml", ".ini", ".bat", ".cmd", ".jsonl"}
SKIP_DIR = {".tmp-tool-results", "__pycache__", "node_modules", ".git", ".回滚", ".snapshots", ".守夜"}
MAX_BYTES = 2 * 1024 * 1024


def _walk(root, use_filter=True):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIR]
        for fn in fns:
            p = os.path.join(dp, fn)
            if os.path.islink(p):
                continue
            if use_filter:
                if os.path.splitext(fn)[1].lower() not in FILTER_EXT:
                    continue
                try:
                    if os.path.getsize(p) > MAX_BYTES:
                        continue
                except OSError:
                    continue
            rel = os.path.relpath(p, ROOT)
            yield rel, p


def _new_files(manifest):
    """当前仓库里不在快照清单中的受保护文件（快照之后新增）。"""
    known = set(manifest["files"])
    return sorted(rel for rel, _ in _walk(ROOT, True) if rel not in known)


MEM = os.path.join(ROOT, "memory")
LAYERS = {"原话": "l0_raw.jsonl", "事实": "l1_facts.jsonl", "摘要": "l2_digest.jsonl", "画像": "l3_profile.json"}
HIST = os.path.join(MEM, "块历史.jsonl")


def _chunks(layer):
    """按行号给出某层的块：(行号, 记录dict)。"""
    p = os.path.join(MEM, LAYERS[layer])
    if not os.path.exists(p):
        return []
    out = []
    for ln, line in enumerate(open(p, encoding="utf-8"), 1):
        line = line.strip()
        if line:
            out.append((ln, json.loads(line)))
    return out


def _chunk_text(layer, ln):
    for n, rec in _chunks(layer):
        if n == ln:
            return rec.get("text", "")
    return None


def _hist():
    if not os.path.exists(HIST):
        return []
    return [json.loads(l) for l in open(HIST, encoding="utf-8") if l.strip()]


def _save_hist(rows):
    tmp = HIST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, HIST)


def chunk_list(layer=None):
    for L in ([layer] if layer else ["原话", "事实", "摘要"]):
        for ln, rec in _chunks(L):
            print(f"{L} #{ln}  {rec.get('t','')}  {rec.get('text','')[:50]}")


def chunk_diff(layer, ln):
    ln = int(ln)
    cur = _chunk_text(layer, ln)
    if cur is None:
        print(f"{layer} #{ln} 不存在")
        return 1
    rows = [r for r in _hist() if r.get("layer") == layer and r.get("ln") == ln]
    if not rows:
        print(f"{layer} #{ln} 没改过，没有历史可 diff")
        return 0
    old = rows[-1].get("old", "")
    d = list(difflib.unified_diff([old], [cur],
                                  fromfile=f"{layer}#{ln} 改前", tofile=f"{layer}#{ln} 现在", lineterm=""))
    print("\n".join(d) if d else f"{layer} #{ln} 跟改前一样")
    return 0


def chunk_restore(layer, ln):
    """把一块改回历史里的旧内容：写回 memory 层，并从块历史里销掉这一笔。"""
    if layer not in LAYERS or layer == "画像":
        print("只能按块回滚 原话/事实/摘要 三层")
        return 1
    rows = _hist()
    idx = None
    for i in range(len(rows) - 1, -1, -1):
        if rows[i].get("layer") == layer and rows[i].get("ln") == int(ln):
            idx = i; break
    if idx is None:
        print(f"{layer} #{ln} 没有可回滚的块历史")
        return 1
    old = rows[idx].get("old", "")
    p = os.path.join(MEM, LAYERS[layer])
    lines = open(p, encoding="utf-8").read().splitlines()
    pos = [i for i, l in enumerate(lines) if l.strip()]
    if int(ln) < 1 or int(ln) > len(pos):
        print(f"{layer} #{ln} 越界")
        return 1
    rec = json.loads(lines[pos[int(ln) - 1]])
    rec["text"] = old
    rec["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
    lines[pos[int(ln) - 1]] = json.dumps(rec, ensure_ascii=False)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)
    del rows[idx]
    _save_hist(rows)
    print(f"已把 {layer} #{ln} 回滚到：{old[:40]}")
    return 0


def show_diff(name=None):
    """看文件级改动：跟快照比，改过的文本文件逐份出 unified diff（只看前 20 行）。"""
    name = _pick(name)
    m = _load(name)
    base = os.path.join(SNAP, name, "files")
    shown = 0
    for rel, meta in m["files"].items():
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p) or _sha(p) == meta["sha256"]:
            continue
        old_p = os.path.join(base, rel)
        try:
            old = open(old_p, encoding="utf-8").read().splitlines()
            cur = open(p, encoding="utf-8").read().splitlines()
        except Exception:
            print(f"--- {rel}（二进制或读不了，跳过）"); continue
        d = list(difflib.unified_diff(old, cur, fromfile=f"快照/{rel}", tofile=f"现在/{rel}", lineterm=""))
        print("\n".join(d[:40]) + ("\n  …（截断）" if len(d) > 40 else ""))
        shown += 1
    if not shown:
        print(f"对 {name} 没有改动")
    return shown


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def snap(note=""):
    ts = time.strftime("%Y%m%d-%H%M%S")
    d = os.path.join(SNAP, ts)
    files_dir = os.path.join(d, "files")
    manifest = {"time": ts, "note": note, "files": {}}
    n = 0
    for root, use_filter in SOURCES:
        if not os.path.isdir(root):
            continue
        for rel, p in _walk(root, use_filter):
            dst = os.path.join(files_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(p, dst)
            manifest["files"][rel] = {"sha256": _sha(p), "size": os.path.getsize(p)}
            n += 1
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    _prune()
    print(f"快照已打好：{ts}（{n} 个文件，{note or '无说明'}）")


def _prune():
    if not os.path.isdir(SNAP):
        return
    snaps = sorted(os.listdir(SNAP))
    for s in snaps[:-KEEP]:
        shutil.rmtree(os.path.join(SNAP, s), ignore_errors=True)


def _snaps():
    if not os.path.isdir(SNAP):
        return []
    return sorted(os.listdir(SNAP))


def _load(name):
    with open(os.path.join(SNAP, name, "manifest.json"), encoding="utf-8") as f:
        return json.load(f)


def _pick(name=None):
    snaps = _snaps()
    if not snaps:
        sys.exit("还没有快照")
    if name and name in snaps:
        return name
    if name and os.path.isdir(os.path.join(SNAP, name)):
        return name
    return snaps[-1]


def list_():
    ss = _snaps()
    if not ss:
        print("还没有快照")
        return
    for s in ss:
        m = _load(s)
        print(f"{s}  {len(m['files'])} 个文件  {m.get('note', '')}")


def audit(name=None):
    """改核心前先审：看现在跟最近快照比，改过哪些、丢了哪些。"""
    name = _pick(name)
    m = _load(name)
    bad, missing = [], []
    for rel, meta in m["files"].items():
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            missing.append(rel)
        elif _sha(p) != meta["sha256"]:
            bad.append(rel)
    added = _new_files(m)
    print(f"改核心前先审（对 {name}）：改过 {len(bad)} 个，丢了 {len(missing)} 个，新增 {len(added)} 个")
    for r in bad[:30]:
        print("  改过", r)
    for r in missing[:30]:
        print("  丢了", r)
    for r in added[:30]:
        print("  新增", r)
    print("确认无误就先 快照 再动手；改坏了 回。")
    return bad, missing


def verify(name=None):
    name = _pick(name)
    m = _load(name)
    bad, missing = [], []
    for rel, meta in m["files"].items():
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            missing.append(rel)
        elif _sha(p) != meta["sha256"]:
            bad.append(rel)
    added = _new_files(m)
    print(f"对 {name} 校验：改过 {len(bad)}，丢了 {len(missing)}，新增 {len(added)}")
    for r in bad[:20]:
        print("  改过", r)
    for r in missing[:20]:
        print("  丢了", r)
    for r in added[:20]:
        print("  新增", r)
    return bad, missing


def restore(name=None, only=None):
    name = _pick(name)
    m = _load(name)
    base = os.path.join(SNAP, name, "files")
    cnt, rm = 0, 0
    for rel in m["files"]:
        if only and rel != only:
            continue
        src = os.path.join(base, rel)
        dst = os.path.join(ROOT, rel)
        if os.path.exists(dst) and os.path.isfile(dst) and _sha(dst) == m["files"][rel]["sha256"]:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        cnt += 1
    if not only:
        for rel in _new_files(m):
            p = os.path.join(ROOT, rel)
            try:
                os.remove(p)
                rm += 1
            except OSError:
                pass
    print(f"已从 {name} 回滚 {cnt} 个文件" + (f"，删除新增 {rm} 个" if not only else f"（只回 {only}）"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit()
    cmd = args[0]
    if cmd == "快照":
        snap(" ".join(args[1:]))
    elif cmd == "列":
        list_()
    elif cmd == "验":
        verify(args[1] if len(args) > 1 else None)
    elif cmd == "审":
        audit(args[1] if len(args) > 1 else None)
    elif cmd == "看改":
        show_diff(args[1] if len(args) > 1 else None)
    elif cmd == "块列":
        chunk_list(args[1] if len(args) > 1 else None)
    elif cmd == "块比" and len(args) > 2:
        sys.exit(chunk_diff(args[1], args[2]))
    elif cmd == "块回" and len(args) > 2:
        sys.exit(chunk_restore(args[1], args[2]))
    elif cmd == "回":
        if len(args) > 2:
            restore(args[1], args[2])
        elif len(args) == 2:
            restore(args[1])
        else:
            restore()
    else:
        print(__doc__)
