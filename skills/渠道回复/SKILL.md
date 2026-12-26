---
name: 渠道回复
display_name: "渠道回复"
description: "回复渠道上架（QQ、飞书留言板、飞书机器人单聊）+ 派活用：收到瓦力消息要回、要派活给别的窗口、渠道耳朵掉线要救时用。口令：QQ、留言板、回他、派活、扔给窗口、耳朵、嘴。 旧名：qq上架我们的豆包记忆。"
---

# 渠道回复（回复渠道 + 派活总纲）

**一句话：QQ / 留言板 / 飞书都是回复信息的渠道，只跟瓦力聊天接令；要干活，自己开一个新的豆包窗口，把任务直接写进去扔给它。**

## 三个回复渠道（同一逻辑：渠道来信 → CDP 唤醒豆包会话 → 用该渠道的嘴回）
| 渠道 | 耳朵（收） | 嘴（回） |
|---|---|---|
| QQ 小窗 | `qq_ear.py`（SnowLuma WS :3001） | `python3 /home/user/Doubao/chats/38461739945609218/qq_say.py "话"` |
| 飞书留言板（「工作区」文档 NmlPdpao1oPoPvxWhb3c0VXG6vg） | `feishu_ear.py`（每 1.2s 读，静止 2s 算说完） | lark-cli 回飞书，**别往文档里写**（防自激） |
| 飞书机器人单聊 oc_4293199eefc58916afca32598d6b7d4b | `feishu_chat_ear.py`（语音条先转写） | `python3 .../feishu_say.py "话"` |

- 豆包会话：`https://www.doubao.com/chat/38461739945609218`，CDP `http://127.0.0.1:9222/json`
- 重启耳朵：`P=$(pgrep -f '^python3 qq_ear.py'|head -1); kill $P; sleep 1; cd /home/user/Doubao/chats/38461739945609218 && (setsid nohup python3 qq_ear.py >> qq_ear.log 2>&1 &)`
- 守护：`/home/user/qqhost/qq_guard.py`（crontab @reboot，15 秒巡检）
- 派活 = 新开一个豆包窗口，把任务全文直接写进去；任务单四件：地盘白名单 / 旧→新映射 / 什么算失败 / 接缝谁负责；回执 `token｜旧名｜新名｜结果`。

## 什么算失败
- 对豆包只喊一句「派活」没开新窗口写任务 = 失败
- 回复脚本没返回 ok 却说回了 = 失败
- 往留言板文档里写回复导致自激 = 失败
- 表情只回数字编号、没翻中文名 = 失败
- 没做却说做了 = 失败

## 闸
- 钱、删文件、给别人发消息先问瓦力；不建定时任务。
- 正本：飞书《QQ上架我们的豆包记忆》 https://my.feishu.cn/docx/Gk9BdV7iqop93ixy35HcdmES6VL ，本地 /home/user/Doubao/chats/38461739945609218/QQ上架我们的豆包记忆.md。

## 渠道通知规矩（2026-12-25 瓦力定）
- **人在哪个窗口，就在哪个窗口回，回完就完**——不再往 QQ / 飞书复读一遍。
- 飞书机器人（feishu_say.py）只用来「补通知没看到的」：
  1. 别的豆包窗口把活干完了，而瓦力人不在那个窗口 → 飞书推一句；
  2. 掉线、卡死、定时任务出事等告警 → 飞书推一句；
  3. 主动找他、他不在任何窗口时 → 飞书轻敲一句。
- 本窗口（瓦力正在看的这个豆包窗口）直接回答的，不另发飞书、不另发 QQ；QQ 来信只在 QQ 回。

## 派活管道（dispatch.py，2026-12-25）
一条命令：派出去 → 守到它答完 → 收回来。
- 同步等结果：`python3 /home/user/Doubao/chats/38461739945609218/dispatch.py "任务全文"`（stdout 打 JSON：ok/sid/answer/elapsed；回执存 `dispatch_results/`）
- 后台跑并飞书推回来：`python3 dispatch.py --notify --timeout 1800 "任务"`（`setsid nohup … &`）
- 原理：CDP 开新豆包标签 → 点「新对话」→ 打字发送 → 看页面停止按钮消失+最后一条回复 4 秒不动 = 答完 → 取回复 → 关标签。
- 任务单照《任务分派》四件：地盘 / 映射表 / 什么算失败 / 接缝。任务里别写"回我QQ"之类，派出去的窗只交件。

## 找东西三级检索
① 向量检索 → ② 关键词直搜（`python3 /home/user/Doubao/chats/38461739945609218/找窗口.py 词1 相近词2`）→ ③ 相近词再搜。禁止按时间排队翻、全量读 trajectory、find 扫大目录。
