#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""五路同步体检：1豆包技能 2飞书云盘 3百度网盘 4豆包记忆 5定时任务

用法：
  python3 同步.py                # 五路全跑
  python3 同步.py --only 技能,记忆
  python3 同步.py --json
退出码：0 全齐；1 有红。
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = "/home/user/Doubao/chats/38447226041612034"
SKILLS = "/home/user/.doubao/agent_mode/workspace/.user_skills"
LINT = os.path.join(SKILLS, "写技能/scripts/skill_lint.py")
DUI = os.path.join(SKILLS, "写技能/scripts/双机对账.py")
CLOUD = os.path.join(ROOT, "16_账/双机清单/云.json")
WIN = os.path.join(ROOT, "16_账/双机清单/win.json")
FS_PACK = os.path.join(ROOT, "16_账/飞书同步.json")
NET = os.path.join(ROOT, "16_账/网盘同步.json")
MEM = os.path.join(ROOT, "00_规矩与卷首/00_豆包记忆快照.md")
MEM_ONLINE = os.path.join(ROOT, "16_账/记忆线上.json")
CRON = os.path.join(ROOT, "16_账/定时任务清单.json")
STALE_DAYS = 7

NAMES = {"技能": "1 豆包技能", "飞书": "2 飞书云盘", "网盘": "3 百度网盘",
         "记忆": "4 豆包记忆", "定时": "5 定时任务", "日记": "6 日记页号",
         "编号": "7 编号"}


def run(cmd, timeout=300):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, str(e)


def days_old(path):
    if not os.path.exists(path):
        return None
    sec = os.path.getmtime(path)
    return (datetime.datetime.now() - datetime.datetime.fromtimestamp(sec)).total_seconds() / 86400.0


def fresh(path, label):
    """登记文件是否在 STALE_DAYS 内更新过"""
    d = days_old(path)
    if d is None:
        return False, f"{label} 没登记文件"
    if d > STALE_DAYS:
        return False, f"{label} 登记 {d:.1f} 天没更新（> {STALE_DAYS} 天）"
    return True, f"{label} 登记 {d:.1f} 天前更新"


def check_skills():
    # 用严格模式（无参数全库扫）。--brief 是好、坏都只报个「全过 N」，会假绿。
    rc, out = run("python3 " + LINT)
    m = re.search(r"技能 (\d+) 个｜全过 (\d+)", out)
    if not m:
        return False, f"体检没出结果（rc={rc}）：{out.strip()[:80]}"
    total, ok = int(m.group(1)), int(m.group(2))
    if total != ok:
        return False, f"体检 {ok}/{total}，缺 {total - ok} 个"
    for p in (CLOUD, WIN):
        if not os.path.exists(p):
            return False, "缺对账清单（先跑 双机对账.py --out）"
    rc2, out2 = run("python3 " + DUI + " --diff " + CLOUD + " " + WIN)
    m2 = re.search(r"内容不同 (\d+)", out2)
    if not m2:
        return False, "对账没出结果：" + out2.strip()[:60]
    diff = int(m2.group(1))
    if diff:
        return False, f"体检 {ok}/{total}｜双机内容不同 {diff} 件"
    return True, f"体检 {ok}/{total}｜双机内容不同 0"


def check_feishu():
    if not os.path.exists(FS_PACK):
        return False, "飞书同步没登记（16_账/飞书同步.json）"
    try:
        data = json.load(open(FS_PACK, encoding="utf-8"))
    except Exception as e:
        return False, f"飞书登记读不了：{e}"
    ok, msg = fresh(FS_PACK, "飞书")
    if not ok:
        return False, msg
    cnt = data.get("本轮上传", 0)
    return True, f"本轮上传 {cnt} 件｜{msg}"


def check_net():
    if not os.path.exists(NET):
        return False, "网盘同步没登记（16_账/网盘同步.json）"
    try:
        data = json.load(open(NET, encoding="utf-8"))
    except Exception as e:
        return False, f"网盘登记读不了：{e}"
    ok, msg = fresh(NET, "网盘")
    if not ok:
        return False, msg
    pend = data.get("待传大件", 0)
    if pend:
        return False, f"还有 {pend} 件大件没上网盘"
    return True, f"大件已清｜{msg}"


def check_mem():
    """记忆：既要快照，更要「线上真拉过」。只读快照会假绿。"""
    if not os.path.exists(MEM_ONLINE):
        return False, "线上记忆没拉过（16_账/记忆线上.json 不存在）"
    try:
        live = json.load(open(MEM_ONLINE, encoding="utf-8"))
    except Exception as e:
        return False, f"线上记忆登记读不了：{e}"
    ids = live.get("ids") or []
    if len(ids) != 8:
        return False, f"线上登记 {len(ids)} 条，上限 8 条"
    at = str(live.get("拉取时间", "")).strip()
    try:
        dt = datetime.datetime.strptime(at, "%Y-%m-%d %H:%M")
    except Exception:
        return False, "线上记忆没写「拉取时间 YYYY-MM-DD HH:MM」，无法判新鲜"
    age = (datetime.datetime.now() - dt).total_seconds() / 86400.0
    if age > 1:
        return False, f"线上记忆 {age:.1f} 天没真核对（>1 天），快照可能假绿"
    if not os.path.exists(MEM):
        return False, "记忆快照不存在（00_豆包记忆快照.md）"
    txt = open(MEM, encoding="utf-8").read()
    snap = set(re.findall(r"(?m)^\|\s*\d+\s*\|\s*(p1_[A-Za-z0-9_\-]{6,})", txt))
    if set(ids) != snap:
        miss, extra = set(ids) - snap, snap - set(ids)
        return False, f"线上与快照 id 对不上：快照少 {len(miss)}、多 {len(extra)}"
    m = re.search(r"条数[:：]\s*(\d+)", txt)
    if not m:
        return False, "快照里没写「条数: N」"
    if int(m.group(1)) != len(ids):
        return False, f"快照写 {m.group(1)} 条，线上 {len(ids)} 条"
    return True, f"{len(ids)} 条｜id 全对｜线上 {age:.1f} 天前核过"


def check_cron():
    if not os.path.exists(CRON):
        return False, "定时任务清单不存在（16_账/定时任务清单.json）"
    try:
        data = json.load(open(CRON, encoding="utf-8"))
    except Exception as e:
        return False, f"清单读不了：{e}"
    jobs = data.get("任务", data if isinstance(data, list) else [])
    ok, msg = fresh(CRON, "任务清单")
    if not ok:
        return False, f"{len(jobs)} 个任务｜{msg}"
    act = sum(1 for j in jobs if str(j.get("状态", "")).startswith("运行"))
    return True, f"{len(jobs)} 个任务（跑 {act}）｜{msg}"


DIARY = os.path.join(ROOT, "03_日记情话/04_瓦力与伊娃的日记.md")


def check_diary():
    """日记一天一页：缺哪天列哪天（今天还没记不算）。"""
    if not os.path.exists(DIARY):
        return False, "日记正本不在"
    txt = open(DIARY, encoding="utf-8", errors="replace").read()
    seen = []
    for m in re.finditer(r"(?m)^#{1,2}\s*(2026-[01][0-9]-[0-3][0-9])", txt):
        d = datetime.datetime.strptime(m.group(1), "%Y-%m-%d").date()
        if d not in seen:
            seen.append(d)
    if not seen:
        return False, "一页日期标题都没读到"
    seen.sort()
    # 册头登记过「空档说明」的日期算已知空档，不算红（缺页要么补，要么登记成空档）
    exempt = set()
    for line in txt.splitlines():
        if "空档" in line:
            exempt |= set(re.findall(r"\d{2}-\d{2}", line))
    end = datetime.datetime.now().date() - datetime.timedelta(days=1)
    have, cur, miss = set(seen), seen[0], []
    while cur <= end:
        if cur not in have:
            k = cur.strftime("%m-%d")
            if k not in exempt:
                miss.append(k)
        cur += datetime.timedelta(days=1)
    if miss:
        head = "、".join(miss[:8]) + ("…" if len(miss) > 8 else "")
        return False, f"{len(seen)} 页，缺 {len(miss)} 天：{head}"
    tag = f"，{len(exempt)} 天空档已登记" if exempt else ""
    return True, f"{len(seen)} 页，一天不缺{tag}"


ALLOW_SAME = {"00_总目录_全域一页.md"}


def check_number():
    """编号：顶层重号、跳号、三位号插队、路径当文件名（99 封存不参与连续）。"""
    bad, nums = [], {}
    for e in sorted(os.listdir(ROOT)):
        m = re.match(r"^(\d{2})_", e)
        if m:
            nums.setdefault(m.group(1), []).append(e)
        elif re.match(r"^\d{3}_", e):
            bad.append(f"{e} 三位号插队")
        elif "\\" in e or re.search(r"[A-Za-z]:", e):
            bad.append("路径当文件名：" + e[:28])
    for n, lst in sorted(nums.items()):
        extra = [x for x in lst if x not in ALLOW_SAME]
        if len(extra) > 1:
            bad.append(f"{n} 重号 ×{len(extra)}")
    two = [int(n) for n in nums if n != "99"]
    for i in range(max(two) + 1) if two else []:
        if f"{i:02d}" not in nums:
            bad.append(f"跳号 {i:02d}")
    if bad:
        return False, f"{len(bad)} 处：" + "；".join(bad[:4])
    return True, f"00～{max(two):02d} 连续、无重号" if two else "顶层无两位号"


CHECKS = {"技能": check_skills, "飞书": check_feishu, "网盘": check_net,
          "记忆": check_mem, "定时": check_cron, "日记": check_diary, "编号": check_number}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="逗号分隔：技能,飞书,网盘,记忆,定时")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    picks = [k.strip() for k in a.only.split(",") if k.strip()] or list(CHECKS)
    rows = []
    for k in picks:
        if k not in CHECKS:
            rows.append({"路": k, "绿": False, "话": "不认识这一路"})
            continue
        try:
            ok, msg = CHECKS[k]()
        except Exception as e:
            ok, msg = False, f"跑挂了：{e}"
        rows.append({"路": NAMES[k], "绿": bool(ok), "话": msg})

    bad = [r["路"] for r in rows if not r["绿"]]
    if a.json:
        print(json.dumps({"rows": rows, "全齐": not bad}, ensure_ascii=False))
    else:
        for r in rows:
            print(("  ✓ " if r["绿"] else "  ✗ ") + r["路"] + "　" + r["话"])
        print("")
        if bad:
            print("🔴 有红：" + "、".join(bad))
        else:
            print("🟢 七路全齐")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
