#!/usr/bin/env python3
# 二向箔 v2 · GitHub 批量扫描
# 流程：搜仓库 -> 并发抓 README -> 先判品类(整套/零件) -> 粗测 18 关(硬词满分/软词半分) -> 闭环闸 5 问封顶 -> 排序出榜
import json, re, sys, time, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

OUT_JSON = os.environ.get("SCAN_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "二向箔_GitHub榜单_v2.json"))

QUERIES = [
    "agent framework stars:>2000",
    "llm agent stars:>2000",
    "ai memory stars:>1000",
    "topic:agent stars:>2000",
    "agent skills stars:>2000",
]

# (维度, 关号, 名, 硬词, 软词)
GATES = [
 ("认知·眼力", 1, "认得出好东西", ["评测","对比","选型","benchmark","evaluation","curated","精选","推荐","最佳"], ["best"]),
 ("认知·眼力", 2, "有雷达扫前沿", ["雷达","前沿","追踪","扫描","监控","monitor","radar","trend","新版本"], ["news","最新"]),
 ("认知·眼力", 3, "知道留什么扔什么", ["清理","去重","归档","生命周期","decay","forget","遗忘","prune"], ["过滤","filter"]),
 ("吸收·拿法", 4, "接上就能用", ["插件","接入","集成","integrat","plugin","安装","install","pip","npm"], ["import","skill"]),
 ("吸收·拿法", 5, "能改成本地口径", ["自定义","模板","custom","config","本地化","workflow","工作流","口径"], ["配置"]),
 ("吸收·拿法", 6, "拿来的有登记找得回", ["索引","检索","知识库","rag","embedding","search","index"], ["搜索","目录","登记"]),
 ("维度·二向箔", 7, "模型可换", ["多模型","换模型","model-agnostic","litellm","ollama","openai","claude","gemini"], ["provider","本地模型"]),
 ("维度·二向箔", 8, "渠道可挂", ["渠道","飞书","qq","微信","抖音","slack","telegram","discord","whatsapp","webhook"], ["消息","email","channel"]),
 ("维度·二向箔", 9, "技能可插", ["技能","skill","mcp","扩展","extension","插件","plugin"], ["工具","tool"]),
 ("闭环", 10, "干完回到记忆", ["记忆","memory","长期记忆","持久化","persist","对话历史"], ["上下文","context"]),
 ("闭环", 11, "有守夜对账", ["定时","计划任务","cron","scheduler","守夜","对账","每日","daily","自动运行"], ["schedule"]),
 ("闭环", 12, "有验收", ["验收","单元测试","单测","pytest","vitest","对账","校验","ci"], ["测试","test","verify","检查"]),
 ("自迭代", 13, "能定位能改能复验", ["自动修复","自我改进","self-improv","feedback loop","迭代","复现","调试","trace"], ["反馈","iterat","debug"]),
 ("自迭代", 14, "改动多端同步", ["同步","sync","多端","多设备","备份","backup","云端","双向"], []),
 ("自迭代", 15, "有版本能回滚", ["回滚","rollback","快照","snapshot","changelog","版本管理"], ["version","版本","git","变更"]),
 ("主权", 16, "正本在自己机器", ["本地","local","私有","private","自托管","self-host","离线","offline"], []),
 ("主权", 17, "不按调用交租", ["开源","open source","mit","apache","自己部署","self-hosted","免费"], ["free"]),
 ("主权", 18, "断网也能跑核心", ["离线","offline","ollama","llama","本地模型","断网","无网"], []),
]

# 闭环闸 5 问 -> 对应关号（只认硬词）
GATE_Q = [(10, "记忆回灌"), (11, "守夜"), (12, "验收"), (15, "回滚"), (18, "断网")]

# 品类判定：明显是零件/合集/教程的仓库信号（只看名/简介/topics，看不懂的留给人工核）
PART_NAME = ["awesome", "-skill", "skills", "-mcp", "mcp-", "plugin", "proxy", "sdk", "library",
             "-lib", "book", "guide", "tutorial", "cheatsheet"]
PART_DESC = ["mcp server", "agent skill", "agent skills", "ai agent skill", "a skill for", "plugin",
             "library", "sdk", "proxy", "compress", "collection of", "curated list", "awesome list",
             "tutorial", "handbook", "database", "vector store", "book"]
PART_TOPICS = {"awesome", "awesome-list", "book", "tutorial", "tutorials", "course",
               "claude-skills", "agent-skills"}

# 人工看过的，按人判为准（自动看走眼的都记在这）
OVERRIDES = {
 "DeusData/codebase-memory-mcp": ("零件档", "人工：MCP 服务器（README：the MCP server is the core）"),
 "HKUDS/Vibe-Trading": ("整套系统", "人工：自带 Web/CLI、记忆、定时研究的交易 Agent 应用"),
 "mvanhorn/last30days-skill": ("零件档", "人工：Agent Skill 插件"),
 "jeecgboot/JeecgBoot": ("整套系统", "人工：低代码平台"),
 "affaan-m/ECC": ("零件档", "人工：Claude Code 插件包（skills/hooks/memory）"),
 "tt-a1i/archify": ("零件档", "人工：给 Agent 装的绘图 skill"),
 "ruvnet/ruflo": ("整套系统", "人工：agent meta-harness，CLI+daemon+记忆+hooks 可独立跑"),
 "headroomlabs-ai/headroom": ("零件档", "人工：压缩库/代理"),
 "volcengine/OpenViking": ("零件档", "人工：上下文数据库"),
 "JuliusBrussee/caveman": ("零件档", "人工：skill + 本地代理"),
 "yetone/magpie": ("零件档", "人工：把各家套餐池子接给 Agent 的代理"),
}

UA = {"User-Agent": "Mozilla/5.0 erxiangbo-scan-v2"}

def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")

def search(q):
    url = ("https://api.github.com/search/repositories?q=" + urllib.parse.quote(q)
           + "&sort=stars&per_page=50")
    for attempt in range(4):
        try:
            return json.loads(get(url, 20)).get("items", [])
        except Exception as e:
            print("retry", q, attempt, e, file=sys.stderr)
            time.sleep(25)
    return []

def fetch_readme(full):
    for name in ("README.md", "readme.md", "README.rst", "README.MD", "README"):
        try:
            return get(f"https://raw.githubusercontent.com/{full}/HEAD/{name}", 12)
        except Exception:
            continue
    return ""

def score(text):
    low = text.lower()
    pts = 0.0
    hits, miss = [], []
    hard_hit = {}
    for dim, no, name, hard, soft in GATES:
        if any(k.lower() in low for k in hard):
            pts += 1
            hits.append(no)
            hard_hit[no] = True
        elif any(k.lower() in low for k in soft):
            pts += 0.5
            hits.append(no)
            hard_hit[no] = False
        else:
            miss.append((no, name))
    s = round(pts / 18 * 100, 1)
    return s, hits, miss, hard_hit

def classify(repo, readme):
    """返回 (品类, 原因)"""
    full = repo.get("full_name") or ""
    if full in OVERRIDES:
        return OVERRIDES[full]
    name = (repo.get("name") or "").lower()
    desc = (repo.get("description") or "").lower()
    topics = set(t.lower() for t in (repo.get("topics") or []))
    if name.startswith("awesome") or (topics & PART_TOPICS):
        hit = sorted(topics & PART_TOPICS)
        return "零件档", ("合集/清单/教程" if name.startswith("awesome") else f"topics:{','.join(hit[:2])}")
    for w in PART_NAME:
        if w in name:
            return "零件档", f"名含「{w}」"
    for w in PART_DESC:
        if w in desc:
            return "零件档", f"简介含「{w}」"
    return "待判", ""

def tier(score, closed, cat):
    if cat == "零件档":
        return "零件档"
    if closed >= 4:
        if score >= 97: return "二向箔"
        if score >= 85: return "整套闭环"
        if score >= 70: return "框架"
        if score >= 50: return "零件"
        if score >= 30: return "工具"
        return "摆件"
    # 没过闭环闸：封在框架以下
    if score >= 70: return "框架"
    if score >= 50: return "零件"
    if score >= 30: return "工具"
    return "摆件"

def main():
    repos = {}
    for q in QUERIES:
        try:
            for it in search(q):
                repos.setdefault(it["full_name"], it)
        except Exception as e:
            print("search fail", q, e, file=sys.stderr)
        time.sleep(7)
    ranked = sorted(repos.values(), key=lambda r: r["stargazers_count"], reverse=True)[:80]
    print("候选仓库:", len(repos), "抓取前", len(ranked), file=sys.stderr)
    with ThreadPoolExecutor(12) as ex:
        readmes = list(ex.map(lambda r: fetch_readme(r["full_name"]), ranked))

    out = []
    for r, rd in zip(ranked, readmes):
        text = (r.get("description") or "") + "\n" + rd
        s, hits, miss, hard_hit = score(text)
        closed_q = [nm for no, nm in GATE_Q if hard_hit.get(no)]
        closed = len(closed_q)
        cat, why = classify(r, rd)
        if cat == "待判":
            cat = "整套系统" if closed >= 3 else "零件档"
            why = f"闭环闸 {closed}/5"
        t = tier(s, closed, cat)
        out.append({
            "full_name": r["full_name"], "stars": r["stargazers_count"],
            "forks": r["forks_count"], "url": r["html_url"],
            "desc": r.get("description") or "", "topics": r.get("topics") or [],
            "cat": cat, "cat_why": why,
            "score": s, "tier": t, "hits": len(hits),
            "closed": closed, "closed_q": closed_q,
            "gate_miss": [nm for no, nm in GATE_Q if not hard_hit.get(no)],
            "miss": [f"{n}.{nm}" for n, nm in miss], "readme_len": len(rd),
        })
    out.sort(key=lambda x: (-x["score"], -x["stars"]))
    json.dump(out, open(OUT_JSON, "w"), ensure_ascii=False, indent=1)

    print("\n=== 整套系统 榜 ===")
    whole = [o for o in out if o["cat"] == "整套系统"]
    for i, o in enumerate(whole[:20], 1):
        print(f"{i:2d}. {o['score']:5.1f} {o['tier']:6s} 闸{o['closed']}/5 {o['full_name']} ({o['stars']}★) 缺:{','.join(o['miss'][:5])}")
    print("\n=== 零件档（只报单维，不给段位）前 10 ===")
    parts = [o for o in out if o["cat"] == "零件档"]
    for o in parts[:10]:
        print(f"  {o['score']:5.1f} {o['full_name']} ({o['stars']}★) {o['cat_why']}")
    print("\n品类:", Counter(o["cat"] for o in out))
    print("段位:", Counter(o["tier"] for o in out))

if __name__ == "__main__":
    main()