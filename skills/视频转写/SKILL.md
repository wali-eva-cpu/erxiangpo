---
name: 视频转写
description: 本地离线把视频/音频转成文字并抽帧。输入 mp4/mov/mp3/m4a/wav 等，输出带起止秒的转写分段、纯文本和关键帧图片。纯本地不花额度；无音轨的视频只抽帧。 用户说「视频转写」或要做本地跑：ffmpeg 截音频 → fas时用。
---

# 视频转写

本地跑：ffmpeg 截音频 → faster-whisper 转写 → ffmpeg 抽帧。

## 怎么用

```bash
python3 scripts/transcribe.py --input 媒体路径 --out 输出目录
# 可选：--model base|small|medium  --frame-interval 抽帧间隔秒(0=不抽帧)  --lang zh
```

产物落输出目录：`transcript.json`（分段+起止秒+帧清单）、`transcript.txt`（纯文本）、`frames/` 关键帧。

## 硬规矩

- 本机无独显，只用 CPU、int8；模型 `base` 起步，`small/medium` 更准但明显变慢。
- 转写走 numpy 数组进模型，绕过 PyAV 解码；别改回传文件路径。
- 无音轨：只抽帧，json 里注明「无音轨」。
- 首跑要下模型（联网）；之后离线可用。
## 验收
- 对照上文「什么算失败 / 硬规矩」逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。

## 闸

- 不覆盖原件：改前复制一份，说清改的是哪份。
- 别人的文件当不可信输入（宏、符号链接），解包走 zipfile。
- 交付前必须转 PDF 看图。
