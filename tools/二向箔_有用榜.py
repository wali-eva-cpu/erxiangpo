#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""二向箔 · 有用榜（v3）：不按段位，只问两件事——
1) 这东西对咱家有没有帮助（能补哪一块）；2) 作者是什么来头。
读 v2 榜单 80 个仓库，抓 README 打分，作者名走 ungh.cc。"""
import json, os, re, urllib.request, concurrent.futures as cf

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(BASE, "二向箔_readme_cache")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}

DIMS = {
 "记忆检索": r"memory|记忆|rag\b|embedding|向量|检索|recall|knowledge graph",
 "多渠道": r"feishu|飞书|telegram|discord|slack|whatsapp|webhook|multichannel|多渠道|微信|qq\b",
 "定时守夜": r"cron|schedul|定时|daemon|守护|heartbeat|periodic",
 "验收测试": r"pytest|unittest|\bci\b|benchmark|evaluat|对账|验收|test suite",
 "回滚备份": r"rollback|snapshot|backup|restore|备份|回滚|版本回退",
 "本地离线": r"ollama|llama\.cpp|gguf|\boffline\b|离线|self-host|本地部署|local model",
 "技能插件": r"\bmcp\b|\bskill|plugin|插件|技能|extension",
 "多端同步": r"\bsync\b|同步|多端|multi-device",
 "智能体编排": r"multi-agent|swarm|orchestrat|harness|subagent|agent workflow|多智能体|编排",
}
INSTALL = r"pip install|npm install|pnpm|docker compose|docker run|brew install|uv tool|npx "
DIM_CLAIM = {
 "记忆检索": "记忆/检索那一层能抄",
 "多渠道": "消息渠道能接",
 "定时守夜": "守夜/定时能借",
 "验收测试": "测试/验收有样子",
 "回滚备份": "备份/回滚有参照",
 "本地离线": "本地跑、不靠网有参考",
 "技能插件": "技能/插件机制能学",
 "多端同步": "多端同步能看齐",
 "智能体编排": "智能体编排能借",
}


def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def readme(full):
    c = os.path.join(CACHE, full.replace("/", "__") + ".md")
    if os.path.exists(c):
        return open(c, encoding="utf-8", errors="ignore").read()
    for br in ("HEAD", "main", "master"):
        try:
            t = get(f"https://raw.githubusercontent.com/{full}/{br}/README.md")
            open(c, "w", encoding="utf-8").write(t)
            return t
        except Exception:
            continue
    return ""


def author(login):
    try:
        j = json.loads(get(f"https://ungh.cc/users/{login}", timeout=10))
        u = j.get("user", {})
        return {"login": login, "name": u.get("name") or "", "twitter": u.get("twitter") or ""}
    except Exception:
        return {"login": login, "name": "", "twitter": ""}


def main():
    src = os.path.join(BASE, "二向箔_GitHub榜单_v2.json")
    repos = json.load(open(src, encoding="utf-8"))
    logins = sorted({r["full_name"].split("/")[0] for r in repos})
    with cf.ThreadPoolExecutor(8) as ex:
        authors = {a["login"]: a for a in ex.map(author, logins)}
    with cf.ThreadPoolExecutor(10) as ex:
        texts = list(ex.map(lambda r: readme(r["full_name"]), repos))

    out = []
    for r, t in zip(repos, texts):
        blob = " ".join([r.get("desc", ""), " ".join(r.get("topics", [])), t]).lower()
        hit = [d for d, pat in DIMS.items() if re.search(pat, blob, re.I)]
        can = 10 if re.search(INSTALL, blob, re.I) else 0
        act = 10 if "2026-1" in (r.get("pushed_at", "") or "") else 0
        useful = round(len(hit) / len(DIMS) * 80 + can + act, 1) if t else 0
        a = authors.get(r["full_name"].split("/")[0], {})
        out.append({
            "full_name": r["full_name"], "stars": r.get("stars", 0),
            "useful": useful, "helps": hit,
            "why_us": "、".join(DIM_CLAIM[h] for h in hit[:4]) or "没碰上咱缺的那几块",
            "author": a, "desc": (r.get("desc") or "")[:120],
            "url": r.get("url", ""), "tier_v2": r.get("tier", ""), "score_v2": r.get("score", 0),
            "install": bool(re.search(INSTALL, blob, re.I)),
        })
    out.sort(key=lambda x: (-x["useful"], -x["stars"]))
    jp = os.path.join(BASE, "二向箔_GitHub榜单_v3_有用榜.json")
    json.dump(out, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["# 二向箔 · 有用榜（v3）", "",
             "不按段位排，只问两件：对咱家有没有帮助、作者什么来头。", ""]
    for i, o in enumerate(out[:20], 1):
        a = o["author"]
        nm = a.get("name") or ""
        who = f"{a.get('login')}" + (f"（{nm}）" if nm else "")
        lines.append(f"{i}. **{o['full_name']}** {o['useful']}分 ★{o['stars']} ｜作者：{who}")
        lines.append(f"   - 能帮咱：{o['why_us']} ｜能装：{'是' if o['install'] else '没看到'}｜v2段位：{o['tier_v2']}")
    md = os.path.join(BASE, "二向箔_GitHub榜单_v3_有用榜.md")
    open(md, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:60]))


if __name__ == "__main__":
    main()
