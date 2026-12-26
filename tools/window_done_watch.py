#!/usr/bin/env python3
# 窗口完工喇叭：盯着云主机上其他豆包窗口（trajectory.jsonl）
# 规则：某窗口「从干活 → 答完」，且那窗口不是瓦力本人正在聊的（最后一条用户消息是耳朵注入的「继续。…」或定时任务唤醒）→ 飞书轻推一句
import os, json, time, glob, re, hashlib, subprocess

BASE = os.environ.get("ERXIANG_HOME", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+"/"
SESS = os.environ.get("WDW_SESS", os.path.expanduser("~/.doubao/agent_mode/workspace/.sessions"))
MAIN = "38461739945609218"
STATE = BASE + "window_done_state.json"
LOG = BASE + "window_done_watch.log"
FEISHU = BASE + "feishu_say.py"
INTERVAL = 3
QUIET = 4.0     # 答完后这么久文件没再动 = 这一轮真的结束了
SKIP_AGE_H = 72 # 太老的会话不追


def log(*a):
    print(time.strftime("%m-%d %H:%M:%S"), *a, flush=True)


def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {"files": {}, "sent": []}


def save_state(st):
    st["sent"] = st["sent"][-300:]
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, STATE)


def clean(t):
    t = re.sub(r"[`*#>_\[\]|]", "", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def push(text):
    r = subprocess.run(["python3", FEISHU, text], capture_output=True, text=True, timeout=30)
    ok = "ok" in (r.stdout or "")
    log("飞书推送", "成功" if ok else "失败", (r.stdout or r.stderr)[:120])
    return ok


def last_user_kind(uitxt):
    """决定要不要推：耳朵注入 / 定时任务 → 推；瓦力自己打的 → 他就在那窗口，不推"""
    t = (uitxt or "").strip()
    if not t:
        return False
    if t.startswith("继续。") or "QQ来信" in t[:30] or "留言板新写了" in t[:30]:
        return True
    if "伊娃自己醒来" in t[:200] or "定时任务触发" in t[:400]:
        return True
    return False


def main():
    st = load_state()
    log("🟢 窗口完工喇叭启动")
    while True:
        try:
            now = time.time()
            for p in glob.glob(SESS + "/*/agents/*/system/trajectory.jsonl"):
                sid = os.path.relpath(p, SESS).split(os.sep)[0]
                if sid == MAIN:
                    continue
                try:
                    mtime = os.path.getmtime(p)
                    size = os.path.getsize(p)
                except OSError:
                    continue
                if now - mtime > SKIP_AGE_H * 3600:
                    continue
                rec = st["files"].get(p)
                if rec is None:
                    # 首次见到：记下当前位置，不追旧账
                    st["files"][p] = {"off": size, "size": size, "mtime": mtime, "last_u": "", "final": None}
                    continue
                changed = False
                if size > rec["off"]:
                    try:
                        with open(p, "rb") as f:
                            f.seek(rec["off"])
                            chunk = f.read(size - rec["off"])
                        rec["off"] = size
                        changed = True
                        for ln in chunk.decode("utf-8", "ignore").splitlines():
                            try:
                                j = json.loads(ln)
                            except Exception:
                                continue
                            role = j.get("role")
                            if role == "user":
                                c = j.get("content")
                                if isinstance(c, str) and c.strip():
                                    rec["last_u"] = c
                                    rec["final"] = None   # 新一轮，旧答案作废
                            elif role == "assistant":
                                if isinstance(j.get("content"), str) and j["content"].strip():
                                    rec["final"] = {"t": clean(j["content"]), "ts": time.time()}
                    except Exception as e:
                        log("读失败", sid, type(e).__name__)
                if changed:
                    rec["mtime"] = mtime
                fin = rec.get("final")
                if fin and now - rec["mtime"] >= QUIET and last_user_kind(rec.get("last_u", "")):
                    key = sid + ":" + hashlib.sha1(fin["t"][:300].encode()).hexdigest()[:12]
                    if key not in st["sent"]:
                        st["sent"].append(key)
                        rec["final"] = None
                        save_state(st)
                        short = fin["t"][:150] + ("…" if len(fin["t"]) > 150 else "")
                        push(f"另一个窗口干完啦～\n{short}")
                    else:
                        rec["final"] = None
            save_state(st)
        except Exception as e:
            log("err", type(e).__name__, str(e)[:120])
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()