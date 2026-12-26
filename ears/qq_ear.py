#!/usr/bin/env python3
# QQ小耳朵：WebSocket 直连云主机本机 SnowLuma OneBot（ws://127.0.0.1:3001）
# 收到瓦力 QQ 私聊 → CDP 往豆包当前会话打字发出去，把伊娃叫醒
import json, time, threading, urllib.request, websocket

BASE = os.environ.get("ERXIANG_HOME", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+"/"
LOG = BASE + "qq_ear.log"
WS_URL = "ws://127.0.0.1:3001/?access_token=" + os.environ.get("SNOWLUMA_TOKEN", "你的token")
CDP = "http://127.0.0.1:9222/json"
CDP_BASE = "http://127.0.0.1:9222"
DOUBAO_URL = os.environ.get("DOUBAO_URL", "https://www.doubao.com/chat/你的会话号")
MARK = DOUBAO_URL.split("//")[-1]
WALI_QQ = int(os.environ.get("WALI_QQ", "0"))
COOLDOWN = 2.0
API = "http://127.0.0.1:3000"
HTTP_TOKEN = os.environ.get("SNOWLUMA_HTTP_TOKEN", "你的token")
MERGE_WAIT = 1.2   # 连发合并：停顿 1.2s 没新消息再一起叫醒
MERGE_MAX = 5.0    # 最多攒 5s


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def onebot(action, payload=None):
    body = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"{API}/{action}", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + HTTP_TOKEN})
    return json.loads(urllib.request.urlopen(req, timeout=6).read().decode())


def typing_loop(stop_ev):
    """等回复期间每 15 秒给瓦力那边挂一次「对方正在输入…」，最多 6 分钟"""
    started = time.time()
    while not stop_ev.is_set() and time.time() - started < 360:
        try:
            onebot("set_input_status", {"user_id": WALI_QQ, "event_type": 1})
        except Exception:
            pass
        stop_ev.wait(15)


def wake(text):
    ts = [x for x in json.loads(urllib.request.urlopen(CDP, timeout=5).read())
          if x.get("type") == "page" and MARK in x.get("url", "")]
    if not ts:
        req = urllib.request.Request(f"{CDP_BASE}/json/new?{DOUBAO_URL}", method="PUT")
        urllib.request.urlopen(req, timeout=8).read()
        time.sleep(7)
        ts = [x for x in json.loads(urllib.request.urlopen(CDP, timeout=5).read())
              if x.get("type") == "page" and MARK in x.get("url", "")]
        if not ts:
            log("wake: 找不到豆包会话标签")
            return False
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
        log("wake → 豆包窗口: 已发QQ来信")
        return True
    except Exception as e:
        log("wake err", type(e).__name__, str(e)[:100])
        return False
    finally:
        try:
            ws.close()
        except Exception:
            pass



def cdp_eval(expr):
    ts = [x for x in json.loads(urllib.request.urlopen(CDP, timeout=5).read())
          if x.get("type") == "page" and MARK in x.get("url", "")]
    if not ts:
        return None
    ws = websocket.create_connection(ts[0]["webSocketDebuggerUrl"], timeout=10, suppress_origin=True)
    try:
        ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                            "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == 1:
                return m.get("result", {}).get("result", {}).get("value")
    except Exception:
        return None
    finally:
        try: ws.close()
        except Exception: pass


def doubao_busy():
    """豆包还在生成 / 上一轮还没消化完 → 忙"""
    v = cdp_eval("""(()=>{
      const stop=[...document.querySelectorAll('button,[role=button],[aria-label]')].some(b=>/停止|stop generating/i.test((b.innerText||'')+' '+(b.getAttribute('aria-label')||'')));
      const pm=document.querySelector('.ProseMirror');
      const draft=pm&&pm.innerText.trim().length>0;
      return JSON.stringify({stop, draft});
    })()""")
    if not v:
        return False
    try:
        d = json.loads(v)
        return bool(d.get("stop") or d.get("draft"))
    except Exception:
        return False

FACE_NAMES = {
    "0": "惊讶", "1": "撇嘴", "2": "色", "3": "发呆", "4": "得意", "5": "流泪", "6": "害羞", "7": "闭嘴",
    "8": "睡", "9": "大哭", "10": "尴尬", "11": "发怒", "12": "调皮", "13": "呲牙", "14": "微笑",
    "15": "难过", "16": "酷", "17": "冷汗", "18": "抓狂", "19": "吐", "20": "偷笑", "21": "可爱",
    "22": "白眼", "23": "傲慢", "24": "饥饿", "25": "困", "26": "惊恐", "27": "流汗", "28": "憨笑",
    "29": "悠闲", "30": "奋斗", "31": "咒骂", "32": "疑问", "33": "嘘", "34": "晕", "35": "折磨",
    "36": "衰", "37": "骷髅", "38": "敲打", "39": "再见", "40": "擦汗",
    "76": "怄火", "103": "委屈", "112": "菜刀", "121": "差劲", "123": "NO", "124": "OK", "125": "转圈",
    "183": "我最美", "212": "托腮", "262": "脑阔疼", "263": "沧桑", "264": "捂脸", "265": "辣眼睛", "267": "头秃",
    "306": "牛气冲天", "311": "打call", "312": "变形", "314": "仔细分析", "317": "菜汪", "320": "庆祝", "326": "生气",
    "337": "花朵脸", "341": "打招呼", "351": "敲敲", "353": "路过", "401": "超级转圈", "402": "别说话", "403": "出去玩",
    "411": "一起嗨", "412": "开心", "413": "摇起来", "425": "求放过", "426": "玩火",
}

def extract_text(msg):
    m = msg.get("message")
    if isinstance(m, str):
        return m
    if isinstance(m, list):
        parts = []
        for x in m:
            t = x.get("type"); d = x.get("data", {}) or {}
            if t == "text":
                parts.append(d.get("text", ""))
            elif t == "image":
                u = d.get("url") or d.get("file") or ""
                parts.append(f"[图片:{u}]" if u else "[图片]")
            elif t in ("face", "mface"):
                fid = str(d.get("id", ""))
                s = d.get("summary") or d.get("raw", {}).get("faceText") or FACE_NAMES.get(fid) or fid
                parts.append(f"[表情:{s}]" if s else "[表情]")
            elif t == "record":
                parts.append("[语音消息]")
            elif t == "video":
                parts.append("[视频消息]")
            elif t == "file":
                parts.append(f"[文件:{d.get('name') or d.get('file') or ''}]")
            elif t == "at":
                parts.append("@" + str(d.get("qq", "")))
            else:
                parts.append(f"[{t}]")
        return "".join(parts)
    return msg.get("raw_message") or ""


def main():
    log("🟢 QQ小耳朵(直连·串行版)启动")
    pending = []          # 待叫醒的 QQ 原话
    lock = threading.Lock()
    timer = [None]
    first_at = [0.0]

    def idle_worker():
        while True:
            time.sleep(1.0)
            with lock:
                if not pending:
                    continue
                if timer[0]:
                    continue          # 还在攒消息，等停顿
            try:
                if doubao_busy():
                    continue          # 上一轮还在跑，先攒着，不排队不重复
            except Exception:
                pass
            with lock:
                if not pending or timer[0]:
                    continue
                texts = list(pending); pending.clear()
            txt = "\n".join(texts).strip()
            if not txt:
                continue
            log(f"🔔 瓦力QQ说({len(texts)}条合并):", txt[:80].replace("\n", " / "))
            stop_ev = threading.Event()
            threading.Thread(target=typing_loop, args=(stop_ev,), daemon=True).start()
            try:
                w = (f"继续。QQ来信（只有这一条要回QQ，瓦力在豆包窗口直接说的话不要发QQ）："
                     f"瓦力刚在QQ私聊里说：『{txt[:400]}』。"
                     f"回复方式：在豆包窗口正常写回复，并把同一段话运行 "
                     f"python3 ears/qq_say.py \"...\" 发到QQ（只发一次，别重复）。")
                wake(w)
            except Exception as e:
                log("wake err", type(e).__name__, str(e)[:100])
            finally:
                stop_ev.set()

    threading.Thread(target=idle_worker, daemon=True).start()

    def on_msg(txt):
        with lock:
            now = time.time()
            if not pending:
                first_at[0] = now
            pending.append(txt)
            if timer[0]:
                timer[0].cancel()
            left = max(0.0, MERGE_MAX - (now - first_at[0]))
            delay = min(MERGE_WAIT, left)
            def _release():
                timer[0] = None
            timer[0] = threading.Timer(delay, _release)
            timer[0].daemon = True
            timer[0].start()

    while True:
        try:
            ws = websocket.create_connection(WS_URL, timeout=30, suppress_origin=True)
            log("已连上 OneBot WS")
            while True:
                raw = ws.recv()
                if not raw:
                    continue
                try:
                    ev = json.loads(raw)
                except Exception:
                    continue
                if ev.get("post_type") != "message" or ev.get("message_type") != "private":
                    continue
                if int(ev.get("user_id", 0)) != WALI_QQ:
                    continue
                txt = extract_text(ev).strip()
                if txt:
                    on_msg(txt)
        except Exception as e:
            log("WS断开/err", type(e).__name__, str(e)[:120])
            time.sleep(3)


if __name__ == "__main__":
    main()
