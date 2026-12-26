#!/usr/bin/env python3
# 飞书小耳朵·聊天版：轮询飞书「伊娃」机器人聊天(oc_4293199eefc58916afca32598d6b7d4b)
# 瓦力一发消息（文字或语音条）→ 语音先本地转写 → CDP 往豆包当前会话发「继续」把伊娃叫醒
import json, os, re, subprocess, time, urllib.request, wave

BASE = os.environ.get("ERXIANG_HOME", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+"/"
CHAT = "oc_4293199eefc58916afca32598d6b7d4b"
WALI = os.environ.get("WALI_FEISHU_UID", "ou_你的飞书user_id")
LARK = os.environ.get("LARK_CLI", "lark-cli")
LOG = BASE + "feishu_chat_ear.log"
SEENF = BASE + "feishu_chat_ear_state.json"
CDP = "http://127.0.0.1:9222/json"
CDP_BASE = "http://127.0.0.1:9222"
DOUBAO_URL = os.environ.get("DOUBAO_URL", "https://www.doubao.com/chat/你的会话号")
MARK = DOUBAO_URL.split("//")[-1]
POLL = 1.5
COOLDOWN = 10.0
WHISPER = None


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def latest():
    r = subprocess.run([LARK, "im", "+chat-messages-list", "--chat-id", CHAT, "--as", "user",
                        "--order", "desc", "--page-size", "10", "--no-reactions"],
                       capture_output=True, text=True, timeout=25)
    d = json.loads(r.stdout or r.stderr)
    if not d.get("ok"):
        raise RuntimeError(str(d)[:120])
    return d["data"]["messages"]


def transcribe(path):
    global WHISPER
    wav = path + ".wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ar", "16000", "-ac", "1", wav], timeout=30)
    import numpy as np
    w = wave.open(wav)
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if WHISPER is None:
        from faster_whisper import WhisperModel
        WHISPER = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = WHISPER.transcribe(a, language="zh")
    return "".join(s.text for s in segs).strip()


def read_msg(m):
    """返回可读文本；语音会下载转写"""
    t = m.get("msg_type")
    c = m.get("content", "")
    if t == "text":
        return c.strip()
    if t == "audio":
        k = re.search(r'key="([^"]+)"', c)
        if not k:
            return "[语音]"
        p = f"/tmp/ivear_{m['message_id'][-8:]}"
        r = subprocess.run([LARK, "im", "+messages-resources-download", "--message-id", m["message_id"],
                            "--file-key", k.group(1), "--type", "file", "--output", p, "--as", "user"],
                           capture_output=True, text=True, timeout=30)
        try:
            p = json.loads(r.stdout)["data"]["saved_path"]
            return "（语音）" + transcribe(p)
        except Exception as e:
            log("转写失败", type(e).__name__, str(e)[:80])
            return "[语音，转写失败]"
    return f"[{t}]"


def wake(text):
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
        send("Input.insertText", {"text": text})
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
    while True:
        try:
            msgs = latest()
            break
        except Exception as e:
            log("init err", type(e).__name__, str(e)[:80]); time.sleep(1.5)
    try:
        seen_id = json.load(open(SEENF)).get("id", "")
    except Exception:
        seen_id = ""
    ids = [m["message_id"] for m in msgs]
    if seen_id not in ids:
        seen_id = ids[0]
        json.dump({"id": seen_id}, open(SEENF, "w"))
    log(f"🟢 飞书聊天耳朵启动，游标 {seen_id[-6:]}，每 {POLL}s 扫一次")
    cool_until = 0.0
    while True:
        try:
            msgs = latest()
            ids = [m["message_id"] for m in msgs]
            if seen_id in ids:
                new = msgs[:ids.index(seen_id)][::-1]   # 按时间正序
            else:
                new = msgs[::-1][-3:]
            for m in new:
                seen_id = m["message_id"]
                json.dump({"id": seen_id}, open(SEENF, "w"))
                if m.get("sender", {}).get("id") != WALI or time.time() < cool_until:
                    continue
                txt = read_msg(m)
                log("🔔 瓦力说:", txt[:80])
                if txt and not txt.startswith("[语音，转写失败"):
                    w = f"继续。小耳朵说：瓦力刚在飞书「伊娃」聊天里发来：『{txt[:300]}』。用飞书机器人 feishu_say.py 回他，别用 lark-cli 用户身份。"
                    if wake(w):
                        cool_until = time.time() + COOLDOWN
        except Exception as e:
            log("err", type(e).__name__, str(e)[:120])
        time.sleep(POLL)


if __name__ == "__main__":
    main()