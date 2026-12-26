---
name: 开源宝库
display_name: "开源宝库"
description: "找免费 API 接口、想从零复刻数据库/Git 这类底层、找某领域的工具清单、或要装/接 OpenClaw（小龙虾，微信/QQ 机器人）时用。口令：开源宝库、开源、免费接口、小龙虾。"
---

# 开源宝库

**一句话：GitHub 前十里挑出来的五件好货，找接口、学原理、找清单、接龙虾都从这进。**

## 五件好货（只认官方仓库）
- **找免费接口 → public-apis** https://github.com/public-apis/public-apis ：按分类翻免费 API，先看 Auth 列要不要 key。
- **学底层 → build-your-own-x** https://github.com/codecrafters-io/build-your-own-x ：从零复刻 Git、数据库、Docker、编辑器等的教程合集，按语言找。
- **找工具/资料 → awesome** https://github.com/sindresorhus/awesome ：各领域清单的总目录，先在这找到对口子清单。
- **接聊天软件替她干活 → OpenClaw（小龙虾）**：
  - 仓库 https://github.com/openclaw/openclaw ｜ 文档 https://docs.openclaw.ai ｜ 官网 https://openclaw.ai
  - 它只是接线板：一头接渠道（微信/QQ/钉钉…），一头接模型。咱本机 7B 走 `http://127.0.0.1:8791/v1`（本地模型窗，OpenAI 兼容）。
  - 本机位置：网关 `127.0.0.1:18789`，配置 `C:\Users\Administrator\.openclaw\openclaw.json`，日志 `~/.openclaw/logs/`。
  - 插件只装官方的：微信 `@tencent-weixin/openclaw-weixin-cli`；QQ `@tencent-connect/openclaw-qqbot`（WebSocket 长连接，不用穿透）。
  - Windows 上要跑 `C:\Program Files\nodejs\node.exe`（v26），默认沙盒里那个 node v22 会被拒。

- **想让电脑自己干活 → awesome-selfhosted** https://github.com/awesome-selfhosted/awesome-selfhosted ：能装在本机自己跑的开源服务清单（网盘、笔记、同步、媒体库…）。

## 怎么用
1. 先对需求选一件：找接口 / 学原理 / 找清单 / 接龙虾。
2. 给了链接就打开官方页；要装东西或改配置，先说完再动手。

## 闸
- 只认官方仓库和官方插件；第三方山寨包、来路不明的脚本不装。
- 不往这些服务传咱的正本、密钥、隐私数据。
- 要装软件、改网关配置、对外发消息、花钱，先问瓦力。

## 验收
- 报出用的是哪一件、官方链接是什么、落到了哪个路径或端口；有一项对不上就是没做成。