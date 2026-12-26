# ears/ — 渠道耳朵

轮询收信 → 放进记忆 → 叫醒 AI 回话。四个脚本，全部脱敏，凭证用环境变量填。

| 文件 | 干什么 | 要填什么（环境变量） |
|---|---|---|
| feishu_ear.py | 盯飞书「工作区」文档，一有新话就叫醒 | `FEISHU_DOC` `WALI_FEISHU_UID` `LARK_CLI` |
| feishu_chat_ear.py | 读飞书私聊消息 | `WALI_FEISHU_UID` `LARK_CLI` |
| qq_ear.py | 连本地 OneBot（SnowLuma）收 QQ 私聊 | `SNOWLUMA_TOKEN` `SNOWLUMA_HTTP_TOKEN` `WALI_QQ` |
| qq_say.py | 往 QQ 发一条 | 同上 |
| feishu_say.py | 往飞书发一条 | 走 `lark-cli` |
| douyin_ear.py | 抖音私信耳朵（CDP 连本机 Chrome，收信→落盘→叫醒） | 复制 `抖音配置.示例.json` 成 `抖音配置.json`，填抖音号与会话页 |
| douyin_mouth.py | 抖音嘴：只给白名单发，发前过敏感词/限速/幂等 | 同上 |

共同前提（抖音耳朵另需 `pip install playwright` 与登录好的 Chrome 调试口）：本机开着浏览器调试口（CDP `127.0.0.1:9222`）、有 `DOUBAO_URL` 指向会话页。
不填就只当样子看——脚本会报错退出，不会替你瞎发。
