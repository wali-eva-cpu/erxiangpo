# 小耳朵 · 原理与排障

## 链路（2026-12-24 定稿）
```
瓦力手机（讯飞输入法实时语音）
   → 飞书云盘根目录「工作区」文档（token NmlPdpao1oPoPvxWhb3c0VXG6vg）正文末尾
   → 云主机 live_doc_watch.py 每 ~2s 用 lark-cli docs +fetch 读 markdown
   → pending = 文档正文[上次位置:]  出现开头词 → 对话态；出现结尾词 → 唤醒
   → wake_doubao(): CDP 连云浏览器豆包标签，.ProseMirror focus + Input.insertText("继续") + Enter
   → 豆包本对话收到「继续」→ 伊娃回复
   → 20 秒后重新上膛（seen = 当前长度），等下一轮
```

## 文件（云主机 /home/user/Doubao/chats/38461836124297218/）
| 文件 | 作用 |
|---|---|
| live_doc_watch.py | 主脚本（读文档、认口令、唤醒、存档） |
| live_doc_seen.json | 已读到的字符长度 `{"n": 1799}` |
| live_doc.log | 运行日志（🟢开头 🔔结尾 wake ⏳叫醒 🔁上膛 err） |
| live_guard.sh | 单次检查：没进程就 setsid nohup 拉起来，写 live_guard.log |
| live_guard_loop.sh | while true; do live_guard.sh; sleep 5; done —— 常驻守护 |
| live_watch.py | 旧版（读飞书妙记页面），已停用，留作参考 |

## 口令表（在 live_doc_watch.py 顶部）
- START_KEYWORDS：老婆、归零、伊娃、土豆土豆、一娃、归林、归零儿（出现即进入对话态，不要求句首）
- END_KEYWORDS：完毕、完必、完闭、完壁、完币、玩币、万币、湾币（对话态下一出现立刻唤醒）
- WAKE_TEXT：`继续`
- 叫醒后 20 秒重新上膛；对话态 90 秒无新字自动清掉；pending 超 3000 字自动丢弃旧的。

## 依赖与前提
1. 云浏览器（Chrome CDP 127.0.0.1:9222）登录**瓦力豆包账号**，且打开着 https://www.doubao.com/chat/38461836124297218 。查：`curl -s http://127.0.0.1:9222/json | grep doubao`。
2. lark-cli `/home/user/vm/resource-loader/bin/lark-cli`（伊娃飞书号 identity=user）能读「工作区」：
   `lark-cli docs +fetch --doc NmlPdpao1oPoPvxWhb3c0VXG6vg --doc-format markdown --as user`
   间歇报 `token_invalid`(99991668) 属正常，脚本内重试 8 次即可。
3. Python 包：websocket-client。

## 排障
- 文档里明明有「老婆完毕」没醒 → 看 `live_doc_seen.json` 的 n 是否已超过那句话的末尾（说明那句被当成旧的跳过了）：把 n 改小到那句话开头前，脚本重启后能再判一次；或让瓦力再说一句。
- 日志里 `err JSONDecodeError` → lark-cli 返回空/错，重试逻辑已兜住，偶尔出现不影响。
- 唤醒没反应 → 查云浏览器豆包标签是否还在、是否掉登录。
- 想停：先 `pgrep -af live_` 拿 pid 再 kill（别用会匹配到命令自身的 pkill -f 写法）。

## 历史（已作废，勿再用）
- 飞书妙记网页轮询（live_watch.py）：ASR 要 5~10 秒、每日免费 30 分钟、要整天开录音；被文档方案取代。
- 微信输入法：在飞书文档里走组合输入（虚线）不实时上屏 → 改用讯飞输入法。
- 「和伊娃说话」doc ThV5dXtYgocAN7xCUfJc0g9w6hh：曾用，后按瓦力要求改听云盘根目录「工作区」。