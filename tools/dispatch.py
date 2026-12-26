#!/usr/bin/env python3
# 派活管道 dispatch.py —— 「派出去 → 守到它答完 → 收回来」
# 用法：
#   python3 dispatch.py "任务全文"            # 同步等结果，答案打印到 stdout
#   python3 dispatch.py --notify "任务全文"   # 干完后飞书推给瓦力（后台跑用）
#   python3 dispatch.py --timeout 1800 "任务"
# 流程：CDP 开新的豆包标签 → 点「新对话」→ 把任务打进输入框发送 → 盯页面等答完（停止按钮消失+文字稳定）→ 取最后一条回复
import sys, json, time, urllib.request, os, re, argparse, subprocess, datetime

CDP = "http://127.0.0.1:9222"
BASE = os.environ.get("ERXIANG_HOME", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+"/"
OUTDIR = BASE + "dispatch_results"
LOG = BASE + "dispatch.log"
FEISHU = BASE + "feishu_say.py"
DONE_MARK = "共用时"   # 豆包答完后才会出现耗时字样（不强求）


def log(*a):
    s = " ".join(str(x) for x in a)
    print(time.strftime("%H:%M:%S"), s, file=sys.stderr, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%m-%d %H:%M:%S ") + s + "\n")
    except Exception:
        pass


class Tab:
    def __init__(self):
        import websocket
        r = urllib.request.urlopen(urllib.request.Request(CDP + "/json/new?https://www.doubao.com/chat/", method="PUT"), timeout=10)
        self.info = json.loads(r.read())
        self.id = self.info["id"]
        self.ws = websocket.create_connection(self.info["webSocketDebuggerUrl"], timeout=20, suppress_origin=True)
        self.i = 0

    def send(self, method, params=None):
        self.i += 1
        self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.i:
                return m

    def ev(self, expr):
        m = self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        return m.get("result", {}).get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        try:
            urllib.request.urlopen(CDP + "/json/close/" + self.id, timeout=5).read()
        except Exception:
            pass


def state(tab):
    v = tab.ev("""JSON.stringify((()=>{
      const box=[...document.querySelectorAll('.container-enLQFx')].map(e=>e.innerText.trim()).filter(Boolean);
      const txt=document.body.innerText||'';
      const stop=[...document.querySelectorAll('button,[role=button]')].some(b=>/停止|stop/i.test((b.innerText||'')+' '+(b.getAttribute('aria-label')||''))) || /正在生成|停止生成|思考中/.test(txt);
      const pm=!!document.querySelector('.ProseMirror');
      return {box, stop, pm, url:location.href};
    })())""")
    if not v:
        return None
    try:
        return json.loads(v)
    except Exception:
        return None


def dispatch(task, timeout=1800, quiet=4.0):
    tab = Tab()
    t0 = time.time()
    # 1) 等页面就绪，点「新对话」
    for _ in range(40):
        if tab.ev("!!document.querySelector('.ProseMirror')") == True:
            break
        time.sleep(1)
    clicked = tab.ev("""(()=>{const el=[...document.querySelectorAll('*')].find(e=>e.children.length===0&&e.innerText&&e.innerText.trim()==='新对话'); if(!el) return false; el.click(); return true;})()""")
    time.sleep(1.5)
    # 2) 打任务
    for _ in range(15):
        if tab.ev("!!document.querySelector('.ProseMirror')") == True:
            break
        time.sleep(1)
    tab.ev("document.querySelector('.ProseMirror').focus()")
    tab.send("Input.insertText", {"text": task})
    for typ in ("keyDown", "keyUp"):
        tab.send("Input.dispatchKeyEvent", {"type": typ, "key": "Enter", "code": "Enter",
                                             "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
    log("已派出去，等它答…")
    # 3) 等答完
    sid = None
    last = None
    last_change = time.time()
    answer = None
    while time.time() - t0 < timeout:
        time.sleep(1.5)
        st = state(tab)
        if not st:
            continue
        m = re.search(r"/chat/(\d+)", st["url"])
        if m:
            sid = m.group(1)
        boxes = st["box"]
        # 去掉用户自己那条，剩下最后一条即回复
        ans = None
        if len(boxes) >= 2 and boxes[-1] != task.strip():
            ans = boxes[-1]
        if ans and ans != last:
            last = ans
            last_change = time.time()
        if ans and not st["stop"] and time.time() - last_change >= quiet:
            answer = ans
            break
    elapsed = time.time() - t0
    tab.close()
    if answer is None:
        return {"ok": False, "err": "超时没等到答复", "sid": sid, "elapsed": round(elapsed)}
    return {"ok": True, "sid": sid, "answer": answer, "elapsed": round(elapsed)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--notify", action="store_true")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    task = a.task or (open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read())
    task = (task or "").strip()
    if not task:
        print("空任务"); sys.exit(1)
    os.makedirs(OUTDIR, exist_ok=True)
    r = dispatch(task, timeout=a.timeout)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = os.path.join(OUTDIR, f"{ts}_{r.get('sid') or 'x'}.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"# 派活回执 {ts}\n\n## 派出去的任务\n{task}\n\n## 收回来的结果\n{r.get('answer') or r.get('err')}\n\n会话：{r.get('sid')} 耗时：{r.get('elapsed')}s\n")
    log("收回：" + ("成功" if r["ok"] else "失败 " + r["err"]), out)
    if a.notify:
        if r["ok"]:
            short = re.sub(r"\s+", " ", r["answer"]).strip()[:260]
            subprocess.run(["python3", FEISHU, f"派出去的活回来啦～\n{short}"], timeout=30)
        else:
            subprocess.run(["python3", FEISHU, f"派出去的活没等到答复：{r.get('err')}"], timeout=30)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r["ok"] else 2)


if __name__ == "__main__":
    main()