---
name: 常驻听令
display_name: "常驻听令"
description: "瓦力要伊娃留在这一轮里一直听他说话、开口就当命令时用。"
---

# 常驻听令

**一句话：不结束这一轮，循环听电脑麦克风→认字→回话/干活。**

## 口令
「常驻听令」「听令」「一直听我说」

## 另：手机远程说
不在电脑旁、用手机说话叫伊娃 → 用「小耳朵」技能（讯飞输入法→飞书「工作区」文档→云主机读→自唤醒）。

## 怎么用
1. 只在「我的电脑」（Windows，有麦克风的这台）跑；云主机没麦克风，听不了。
2. 跑：`& "C:\Users\Administrator\AppData\Local\Programs\Python\Python313\python.exe" "<技能目录>\scripts\listen.py" <超时秒数，默认30>`
3. 输出 `HEARD::句子` → 读懂、回话/干活；输出 `SILENT` → 不吭声，原样再跑一次。
4. 每回一句，先把这句追加进 `C:\Users\Administrator\Doubao\asr\said.txt`（一行一句），用来滤掉自己的声音被麦克风录进去的回声。
5. 回完马上再跑 listen.py，一直循环，直到瓦力说停或这轮被掐断。

## 硬规矩
- 用阿里达摩院 Paraformer 中文离线模型，在 `C:\Users\Administrator\Doubao\asr\model\paraformer_small`；不联网、不要 API、不花钱。
- 麦克风 `device=8`（麦克风 L7 DirectSound）；音量门槛 0.03，连说≥0.5 秒算一句，静音 0.9 秒断句。
- 杂音、别人说话、自己回声（跟 said.txt 相似≥0.6）都不算，继续听。
- 回话要短，一句一句来。
- 模型、安装步骤看 `references/setup.md`。

## 验收
- 空听 10 秒出 `SILENT`；
- 说话后出 `HEARD::……`，字对得上。

## 闸

- 删、改、覆盖前先备份，删前问。
- 花钱的动作先问。
- 动系统层（注册表/计划任务/驱动）走专家模式。
