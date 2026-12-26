#!/usr/bin/env python3
# 伊娃的飞书嘴：用「伊娃」机器人（群自定义机器人 webhook，瓦力与伊娃的单聊）发消息
import sys, json, urllib.request
HOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/b4a91bed-59b1-47ed-82ef-bb0bd8175eec"
def say(text):
    body = json.dumps({"msg_type": "text", "content": {"text": text}}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(HOOK, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    r = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
    return r.get("code") == 0, r
if __name__ == "__main__":
    text = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
    ok, r = say(text)
    print("ok" if ok else "FAIL", r)
    sys.exit(0 if ok else 1)
