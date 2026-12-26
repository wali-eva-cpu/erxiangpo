---
name: 演示图
description: 要做效果图、演示图、设计稿、界面预览、仪表盘看板、UI 对比、演示视频时用。用户说「效果图」「演示图」「长啥样」「给我看看界面」「做个演示视频」「样片」「动态封面」「逐帧动画」「把 HTML 做成 mp4」时触发。演示视频的逐帧+ffmpeg 完整做法见 references/代码动画出片.md 与 scripts/。铁律：一律 HTML/CSS + chromium 截图跑出来，零额度；图上数据必须真读，字必须能复制。绝对禁止调 image_gen / image_edit / video_generation。
---

# 演示图必须代码跑

**一句话：要看"我们自己的东西长什么样"，写代码跑；生成模型只画世界上没有的东西，且先问一句再花。**

## 一、两问定生死
1. 要展示的是**我们已有的东西**吗？→ 是：代码跑（界面、App 截图、仪表盘、书页排版、图表、UI 对比）。
2. 不是：是"要个样子"（图标/海报/插画/氛围图）→ 才可以生成模型，**先说"会花额度，跑不跑"**，得"是"才动；是"要个真东西"（数据/文字/版式）→ 还是代码跑。

## 二、标准动作
```bash
mkdir -p /home/user/Doubao/chats/<会话>/14_仪表盘/效果图_<主题>_<日期>
# 写 HTML：宽 540、高 1200，2 倍 = 1080×2400；字体用本地 Noto，不指望联网
```
```python
from playwright.sync_api import sync_playwright
import os
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/local/bin/chromium",
                          args=["--no-sandbox", "--font-render-hinting=none"])
    pg = b.new_page(viewport={"width":540,"height":1200}, device_scale_factor=2)
    pg.goto("file://" + os.path.abspath("页面.html"))
    pg.wait_for_timeout(1200)
    pg.screenshot(path="效果_xxx.png")
    b.close()
```
- 演示视频：CSS/JS 动画逐帧截图 + `ffmpeg` 合成，或 playwright 录屏
- 字体坑：`Noto Serif CJK SC` 用 `font-weight:200` 匹配不到细体，得 fontTools 抽 SC 成 `.otf` 再 `@font-face`（现成在 `.work/极简_20261219/f_*.otf`）

## 三、三条硬约束
1. 数据从 `data.json` / `version.json` / 实际文件读，**一个字不许编**
2. 图上每个字都能复制、能搜索、能校对
3. 不许调 `image_gen` / `image_edit` / `video_generation`（这一条没有例外）

## 四、什么算失败
- 演示图是生成模型出的 → 失败，删了重做
- 图上数字对不上源文件 → 失败
- 说"我跑代码出图"却贴生成图链接 → 严重失败
- 该问没问就花额度 → 失败
## 验收
- 对照上文「什么算失败 / 硬规矩」逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。
