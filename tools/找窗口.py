#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""找窗口 / 找旧事 —— 三级检索，禁止按时间穷举。
用法：
  python3 找窗口.py 聆屿 flexichrono [更多关键词...]
  只传一个词也行；相近词自己用空格并列写上，脚本会逐个试。
顺序：① 记忆向量检索（检索.py，毫秒级）→ ② 关键词直搜所有窗口 trajectory → ③ 相近词再搜。
命中后只打印命中窗口 + 含关键词的那几句话，不整篇读。
"""
import os, sys, glob, subprocess, json

SESS = os.environ.get("DOUBAO_SESS", os.path.expanduser("~/.doubao/agent_mode/workspace/.sessions"))
MAIN = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 38461739945609218
RETRIEVE = os.environ.get("RETRIEVE_PY", "")

def vec(kw):
    if not os.path.exists(RETRIEVE):
        return
    try:
        out = subprocess.run(["python3", RETRIEVE, "--top", "3", kw], capture_output=True, text=True, timeout=8).stdout.strip()
        if out:
            print("【① 向量检索】"); print(out[:600])
    except Exception as e:
        print("向量检索跳过:", e)

def kw_search(kw):
    hits = []
    for p in glob.glob(f"{SESS}/*/agents/*/system/trajectory.jsonl"):
        sid = p.split("/.sessions/")[1].split("/")[0] if "/.sessions/" in p else p.split("/sessions/")[1].split("/")[0]
        if sid == MAIN:
            continue
        try:
            r = subprocess.run(["grep", "-c", "-F", kw, p], capture_output=True, text=True, timeout=10)
            if r.stdout.strip() not in ("", "0"):
                hits.append((sid, int(r.stdout.strip())))
        except Exception:
            pass
    return hits

def main():
    kws = [k for k in sys.argv[1:] if k.strip()]
    if not kws:
        print(__doc__); return
    vec(kws[0])
    for i, kw in enumerate(kws):
        tag = "② 关键词" if i == 0 else "③ 相近词"
        hits = kw_search(kw)
        print(f"【{tag}『{kw}』】命中 {len(hits)} 个窗口")
        for sid, n in hits[:8]:
            print(f"  {sid}  ({n} 处)")
        if hits:
            sid = hits[0][0]
            p = glob.glob(f"{SESS}/{sid}/agents/*/system/trajectory.jsonl")[0]
            for line in open(p, encoding="utf-8", errors="ignore"):
                if kw in line:
                    try:
                        c = json.loads(line).get("content") or ""
                    except Exception:
                        continue
                    if kw in str(c):
                        s = str(c); j = s.find(kw)
                        print("   >", s[max(0, j-80): j+160].replace("\n", " "))
                    break
            return

if __name__ == "__main__":
    main()