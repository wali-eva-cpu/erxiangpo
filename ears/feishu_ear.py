#!/usr/bin/env python3
# 飞书小耳朵（无口令版）：轮询飞书「工作区」文档 → 瓦力一写新话 → 往豆包当前会话发「继续」把伊娃叫醒
# 被叫醒的伊娃：读文档最新内容，用飞书(lark-cli im +messages-send --user-id ou_你的飞书user_id)回瓦力；不要往文档里写东西（防自激）
import json, os, re, subprocess, time, urllib.request

BASE = os.environ.get("ERXIANG_HOME", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+"/"
DOC = os.environ.get("FEISHU_DOC", "你的飞书文档token")
LARK = os.environ.get("LARK_CLI", "lark-cli")
LOG = BASE + "feishu_ear.log"
SEENF = BASE + "feishu_ear_state.json"
CDP = "http://127.0.0.1:9222/json"
CDP_BASE = "http://127.0.0.1:9222"
DOUBAO_URL = os.environ.get("DOUBAO_URL", "https://www.doubao.com/chat/你的会话号")
MARK = DOUBAO_URL.split("//")[-1]
WAKE_TEXT = "继续。小耳朵说：瓦力刚在飞书「工作区」写了新话，读最新内容，然后用飞书回他。"
ZW = re.compile(r"[\u200b-\u200f\u2060-\u206f\ufeff]")
STABLE = 2.0      # 新文字静止多久算说完
POLL = 1.2        # 轮询间隔（秒）
COOLDOWN = 12.0   # 唤醒后冷却


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def read_body():
    for _ in range(4):
        try:
            r = subprocess.run([LARK, "docs", "+fetch", "--doc", DOC, "--doc-format", "markdown", "--as", "user"],
                               capture_output=True, text=True, timeout=25)
            d = json.loads(r.stdout or r.stderr)
            if d.get("ok"):
                return d["data"]["document"]["content"]
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError("fetch failed")


def wake():
    def tabs():
        return json.loads(urllib.request.urlopen(CDP, timeout=5).read())
    ts = [x for x in tabs() if x.get("type") == "page" and MARK in x.get("url", "")]
    if not ts:
        req = urllib.request.Request(f"{CDP_BASE}/json/new?{DOUBAO_URL}", method="PUT")
        urllib.request.urlopen(req, timeout=8).read()
        time.sleep(7)
        ts = [x for x in tabs() if x.get("type") == "page" and MARK in x.get("url", "")]
        if not ts:
            log("wake: 找不到豆包会话标签")
            return False
    import websocket
    ws = websocket.create_connection(ts[0]["webSocketDebuggerUrl"], timeout=15, suppress_origin=True)
    i = [0]

    def send(method, params=None):
        i[0] += 1
        ws.send(json.dumps({"id": i[0], "method": method, "params": params or {}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == i[0]:
                return m
    try:
        r = send("Runtime.evaluate", {"expression": "!!document.querySelector('.ProseMirror')", "returnByValue": True})
        if not r.get("result", {}).get("result", {}).get("value"):
            log("wake: 输入框不在（豆包可能掉登录）")
            return False
        send("Runtime.evaluate", {"expression": "document.querySelector('.ProseMirror').focus()"})
        send("Input.insertText", {"text": WAKE_TEXT})
        for typ in ("keyDown", "keyUp"):
            send("Input.dispatchKeyEvent", {"type": typ, "key": "Enter", "code": "Enter",
                                            "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        log("wake → 豆包窗口: 已发「继续」")
        return True
    except Exception as e:
        log("wake err", type(e).__name__, str(e)[:100])
        return False
    finally:
        try:
            ws.close()
        except Exception:
            pass


def main():
    body = None
    while body is None:
        try:
            body = read_body()
        except Exception as e:
            log("init err", type(e).__name__, str(e)[:80]); time.sleep(1.5)
    try:
        sv = json.load(open(SEENF)).get("n", len(body))
        seen = sv if 0 <= sv <= len(body) else len(body)
    except Exception:
        seen = len(body)
    json.dump({"n": seen}, open(SEENF, "w"))
    log(f"🟢 飞书小耳朵启动，已读 {seen}/{len(body)} 字，每 {POLL}s 扫一次")
    last_len = len(body)
    last_change = 0.0
    cool_until = 0.0
    while True:
        try:
            now = time.time()
            nb = read_body()
            if len(nb) < seen:                     # 文档被删短/重写
                log("✏️ 文档变短，重置游标")
                seen = len(nb); json.dump({"n": seen}, open(SEENF, "w"))
            if len(nb) != last_len:
                last_len = len(nb); last_change = now
            if now < cool_until:
                time.sleep(POLL); continue
            pending = nb[seen:]
            if pending.strip() and (now - last_change) >= STABLE:
                log("🔔 发现新话:", repr(ZW.sub('', pending).strip()[:60]))
                if wake():
                    seen = len(nb)
                    json.dump({"n": seen}, open(SEENF, "w"))
                    cool_until = time.time() + COOLDOWN
                    log(f"⏳ 冷却 {int(COOLDOWN)}s")
            elif not pending.strip():
                seen = len(nb) if len(nb) >= seen else seen
        except Exception as e:
            log("err", type(e).__name__, str(e)[:120])
        time.sleep(POLL)


if __name__ == "__main__":
    main()