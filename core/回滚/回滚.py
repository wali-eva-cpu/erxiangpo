#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# -*- coding: utf-8 -*-
"""回滚.py — 快照与一键回滚（二向箔 / self-running-agent）
用法：
  python3 回滚.py 快照 [说明]     打一份快照（默认打到 .回滚/snapshots/时间戳/）
  python3 回滚.py 列             列出所有快照
  python3 回滚.py 验 [快照名]    对当前正本做校验，看有没有被改坏（不传默认最新快照）
  python3 回滚.py 审 [快照名]    改核心前先审：列出跟最近快照比改过/丢了哪些文件
  python3 回滚.py 回 [快照名]    一键回滚整份（不传默认上一步快照）
  python3 回滚.py 回 <快照> <相对路径>  只回滚单个文件
保留最近 30 份快照。
"""
import hashlib, json, os, shutil, sys, time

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
SKIP_DIR = {".tmp-tool-results", "__pycache__", "node_modules", ".git", ".回滚", ".snapshots", ".守夜", "memory"}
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
    print(f"改核心前先审（对 {name}）：改过 {len(bad)} 个，丢了 {len(missing)} 个")
    for r in bad[:30]:
        print("  改过", r)
    for r in missing[:30]:
        print("  丢了", r)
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
    print(f"对 {name} 校验：改过 {len(bad)}，丢了 {len(missing)}")
    for r in bad[:20]:
        print("  改过", r)
    for r in missing[:20]:
        print("  丢了", r)
    return bad, missing


def restore(name=None, only=None):
    name = _pick(name)
    m = _load(name)
    base = os.path.join(SNAP, name, "files")
    cnt = 0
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
    print(f"已从 {name} 回滚 {cnt} 个文件" + (f"（只回 {only}）" if only else ""))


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
    elif cmd == "回":
        if len(args) > 2:
            restore(args[1], args[2])
        elif len(args) == 2:
            restore(args[1])
        else:
            restore()
    else:
        print(__doc__)
