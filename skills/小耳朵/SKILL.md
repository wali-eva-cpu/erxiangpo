---
name: 小耳朵
display_name: "小耳朵"
description: "瓦力在外面用手机说话，要伊娃在豆包对话窗里实时听见、听到口令就自己醒来接话时用。口令：小耳朵、实时小耳朵、开小耳朵、文档听写唤醒。"
---

# 小耳朵

> **2026-12-24 起已换新链路：手机端用自绘「留言板」App，见技能「留言板」（口令：留言板）。本技能里读文档认「老婆…完毕」的旧办法已作废，只留作查旧账。**


**一句话：手机讯飞输入法实时语音打进飞书「工作区」文档 → 云主机每 2 秒读一次 → 读到「老婆……完毕」就用 CDP 往本对话发「继续」把伊娃叫醒。**

## 口令
「小耳朵」「实时小耳朵」「开小耳朵」

## 怎么用
1. 云主机上开（用现成脚本，已在 `scripts/`，本机 Windows 只留文档，脚本跑在云主机）：
   ```bash
   cd /home/user/Doubao/chats/38461836124297218
   (setsid nohup bash live_guard_loop.sh >> live_guard.log 2>&1 < /dev/null &)   # 守护循环，每5秒自愈
   ```
   守护会自动拉起 `live_doc_watch.py`；进度存 `live_doc_seen.json`，重启不丢口令。
2. 瓦力手机上：打开讯飞语音输入 → 飞书云盘根目录「工作区」文档（token `NmlPdpao1oPoPvxWhb3c0VXG6vg`）→ 在正文末尾说「老婆……完毕」。**说话时前面多几个字没关系**，只要这段里出现开头词。
3. 脚本看到 开头词（老婆/归零/伊娃/土豆土豆/一娃/归林/归零儿）进入对话态 → 看到 结尾词（完毕/完必/完闭/完壁/完币/玩币/万币/湾币）→ `wake_doubao()` 往 `https://www.doubao.com/chat/38461836124297218` 的 `.ProseMirror` 打字回车发「继续」→ 伊娃被叫醒回复 → 20 秒后自动重新上膛。
4. 看状态：`tail -20 live_doc.log`、`cat live_doc_seen.json`、`pgrep -af live_`。

## 硬规矩（闸）
- 只在**云主机 vm**上跑；依赖：云浏览器 Chrome CDP `127.0.0.1:9222` 且登录着瓦力豆包账号开着本对话；`lark-cli`（伊娃飞书号）能读「工作区」文档。
- 文档必须是根目录加星号的**「工作区」**（唯一留在根目录的文档），别换成别的；不要动它的内容。
- 微信输入法在飞书文档里是虚线不实时上屏，**要瓦力用讯飞**。
- lark-cli 读文档会间歇报 `token_invalid`，脚本已自动重试 8 次，别自己反复重装/重登。
- 妙记那套（live_watch.py）有 30 分钟/日免费额度且延迟 5~10 秒，已被小耳朵取代；别再启用。
- 不要随便 `pkill -f live_watch.py`（会把自己这条命令也杀掉），用 `pgrep` 拿 pid 再 `kill`。

## 验收
- 云主机：`pgrep -af live_` 能看到 `live_guard_loop.sh` 和 `python3 -u live_doc_watch.py` 两个进程。
- 杀掉 `live_doc_watch.py` 后 5 秒内自动回来，`live_guard.log` 多一行 `guard: restarted`。
- 瓦力在「工作区」末尾说「老婆，完毕」→ 2 秒内 `live_doc.log` 出现 `🟢 开头口令`、`🔔 结尾口令，立刻叫醒`、`wake →豆包窗口: 继续`，随后豆包本窗口收到「继续」。

## 细节
- 机制、脚本逐段说明、排障、旧方案对照：见 `references/setup.md`。
- 脚本副本在飞书云盘「豆包技能/小耳朵/scripts/」以及云主机 `.user_skills/小耳朵/scripts/`。