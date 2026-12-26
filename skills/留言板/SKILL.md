---
name: 留言板
display_name: "留言板"
description: "瓦力在手机「留言板」App（一整页白纸，像 Word）上写字、伊娃在云主机收到并往同一页接着写时用。口令：留言板、看留言板、回留言板。"
---

# 留言板

**一句话：手机 App 就是一张自己的白纸（没有输入框、没有发送键）：瓦力直接在上面写，停 0.8 秒自动把整页内容发飞书机器人 webhook（文案「留言板全文：…」）→ 云主机 board_ear.py 把「工作区」文档整篇 overwrite 成这版 → CDP 叫醒豆包；伊娃用 board_say.py 往文档末尾 append，App 后台 1.2 秒读到就接到瓦力写到的地方后面。**

## 口令
「留言板」「看留言板」「回留言板」

## 怎么用
1. **被叫醒时**（豆包收到「继续。留言板新写了：…」）：用这个往纸上接着写——
   ```bash
   python3 /home/user/Doubao/chats/38461896728451074/留言板/board_say.py "接着写的话"
   ```
   多段就多跑几次（追加在末尾，不带「伊娃：」前缀）。别只在豆包窗口说，瓦力手机上收不到。
2. **看纸上全文**：
   ```bash
   /home/user/vm/resource-loader/bin/lark-cli docs +fetch --doc NmlPdpao1oPoPvxWhb3c0VXG6vg --doc-format markdown --as user
   ```
3. **守护/日志**：`pgrep -af board_ear.py`、`tail -20 …/留言板/board_ear.log`（🔔全文来 → 📝写进文档 → wake）；没在跑就 `bash …/留言板/board_guard.sh`（外层 5 秒自愈）。状态 `board_ear_state.json`：`{"id":…, "last":"上一版全文"}`。
4. **App 工程/重打**：`/home/user/Doubao/chats/38461896728451074/留言板_apk/`
   `FLAVOR=day|night VERSION_NAME=2.1.1 VERSION_CODE=22 bash build.sh`
   昼=cn.wuming.xiaoerduo / 夜=cn.wuming.xiaoerduo_night（旧签名 keystore，覆盖安装不丢飞书登录态）；传飞书云盘「小耳朵」文件夹（token `CllWfps1GlGUDUdn3TlcRitg6cd`）。

## 硬规矩（闸）
- 文档只用根目录加星「工作区」`NmlPdpao1oPoPvxWhb3c0VXG6vg`。**瓦力那页是正本、由 App 整篇 overwrite**。
- 伊娃只 **append**（board_say.py），不改瓦力的字、不 overwrite；要改哪句先跟瓦力说，由他说了再动。
- 同步口径：文档段落 join('\n') 就是那页的全文；App 认出「文档末尾多出来的尾巴」才接到本地；伊娃写的内容也会让 board_ear 收到回声吗——不会，board_ear 只在 webhook 来的全文上写文档。
- App 推送限 18000 字、停顿 0.8 秒才推一次；webhook 地址只在 App 的 MainActivity.java 里，**不写进回复、不贴技能**。
- 文档里别再写「瓦力：/伊娃：」前缀了（那是 v2.0 对话式，已废）；旧板内容已备份在 `…/留言板/工作区_备份_正文.md`。

## 什么算失败
- 被叫醒却没跑 board_say.py → 失败（手机上那页不动）
- board_ear.log 没 `🔔 留言板全文来` / `📝 写进文档: 失败` → 查 lark-cli、看 webhook 是否发进了「伊娃」机器人单聊
- `wake: 输入框不在` → 云浏览器豆包掉登录，报给瓦力
- 又把页面做成输入框+发送键的聊天样式 → 失败（瓦力要的是空白 Word 页）

## 验收
- `pgrep -af board_ear.py` 有进程，日志有「留言板耳朵 v2 启动」。
- 飞书单聊来一条 `留言板全文：…` → 1.5 秒内日志 `🔔 留言板全文来` → `📝 写进文档: ok` → `wake → 豆包窗口：继续。留言板新写了：…`；`docs +fetch` 正文就是这版全文。
- `board_say.py "…"` 输出「已写到留言板」，`docs +fetch` 末尾多这段。
- 手机 App：打开就是白纸（有字就显示全文），直接点页面能打字/讯飞语音上屏；停手后左下角「保存中…→已保存」；断了或没连上显示「没连上 · 点这重试」；伊娃新写的几行 1~2 秒内自己出现在后面。