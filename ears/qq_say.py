#!/usr/bin/env python3
# 伊娃的QQ嘴：直接调云主机本机 SnowLuma OneBot HTTP，用QQ小号私聊发给瓦力
import os, sys, json, time, random, urllib.request

API = "http://127.0.0.1:3000"
TOKEN = os.environ.get("SNOWLUMA_HTTP_TOKEN", "你的token")
WALI_QQ = int(os.environ.get("WALI_QQ", "0"))


def say(text):
    body = json.dumps({"user_id": WALI_QQ,
                       "message": [{"type": "text", "data": {"text": text}}]},
                      ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(API + "/send_private_msg", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + TOKEN})
    return json.loads(urllib.request.urlopen(req, timeout=15).read().decode())


def bubble_delay(next_text=""):
    ln = len(next_text or "")
    typing = 350 + ln * 110  # 约每秒 9 个字
    return min(4.5, max(0.7, typing / 1000.0)) * (0.8 + random.random() * 0.5)


def split_lines(text):
    out = []
    for line in str(text).splitlines():
        line = line.strip()
        if line:
            out.append(line)
    return out or [str(text).strip()]


if __name__ == "__main__":
    text = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
    parts = split_lines(text)
    ok = True
    r = None
    for i, part in enumerate(parts):
        if i:
            time.sleep(bubble_delay(part))
        try:
            r = say(part)
            if not (r.get("status") == "ok" or r.get("retcode") == 0):
                ok = False
        except Exception as e:
            r = repr(e); ok = False
    print("ok" if ok else "FAIL", str(r)[:160])
    sys.exit(0 if ok else 1)
