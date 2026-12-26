---
name: 出包
description: 给某个应用重新打 APK、推更新站、把版本记进总表时用。用户说「出个包」「发版」「推更新」「让老用户能收到新版」时触发。规矩：一页双存（正本 HTML + 当前 APK 同夹），所有 APK 必带检测更新三要素。不用于改桌面（那走「我的世界」），不用于发网页。
---

# 出包发版

**一句话：正本 HTML 是唯一源头，出包只认正本；一页双存，双号对齐，三要素齐全。**

## 一、出包前先核对三件
1. 正本 HTML 在哪（`15_应用/<序号_应用名>/` 下 `<应用名>.html`）
2. 当前版本号、versionCode（读 `version.json` 或源码里的 `VERSION_TAG`）
3. 更新站目录在哪个 app（每个应用一个独立 `version.json`）

## 二、动手
```bash
cd /home/user/Doubao/chats/38447226041612034
ls 15_应用/                     # 看目标应用夹
cat 15_应用/00_应用总表.md      # 版本号 / md5 都在表里，改完要跟改
```
- 出包：进应用夹的打包目录，`VERSION_NAME=x.y.z VERSION_CODE=NN bash build.sh`
- 推站：`bash push_update.sh dist/<应用名>_vx.y.z.apk x.y.z NN "notes"`
- 落位：`dist/` 里留 `*.apk`；正本 HTML 与 APK **同夹双存**

## 二·五、收尾必过闸：五处一致闸（2026-12-26 加，防复发）
```bash
cd /home/user/Doubao/chats/38447226041612034/16_账/android_stable
python3 五处一致闸.py          # 全查（含线上），必须 exit 0 才算发完
python3 五处一致闸.py --local  # 只改本/出包时快查（约 1.5 秒）
```
- 它按 `15_应用/00_应用总表.md` 的 app 表，查 11 个应用**五处一致**：
  **总表版本/code = 本地 APK(aapt) = APK 里 assets/www/index.html md5(= 正本 HTML) = 更新站 version.json/线上 APK = 商店 app_list + version.json + 线上 md5**；总表「校验值」表也一起核。
- **任一不一致 exit 1 并印修法**。改了正本没重出 APK、只改总表、漏推站、漏推商店 → 全都会被拦。
- 推更新站只走 `python3 推更新站.py <id>`；推商店只走 `bash 推商店清单.sh`（= `python3 推商店.py`，会连商店 version.json 一起重写并回读）。别只手改 app_list。
- 闸自己自测：`python3 五处一致闸_自测.py`（造 5 种不一致应全被拦，完了还原）。
- 出了新版本还要：云盘覆盖正本 HTML + 当前 APK（`lark-cli drive +upload --file-token <旧token>` / 新 APK 用 `--folder-token`），并改总表「校验值」表。

## 三、三要素（缺一不算交付）
1. 设置/关于页有「版本更新」入口，点了立刻查
2. 启动约 2.5 秒静默查一次，有新版才弹卡
3. 自有更新站：`{versionName, versionCode, url, md5, notes}`，`url` 带 `?t=<时间戳>` 绕缓存

## 四、什么算失败
- 包内没有「版本更新」入口，或点了白屏 → 失败
- 没有 version.json，或 url 不带时间戳（反复收不到新版）→ 失败
- `versionCode` 没涨（安卓装不上）→ 失败
- 只发网页没出包，或只出包没推站 → 失败
- `15_应用/00_应用总表.md` 的版本号/md5 没跟改 → 失败
- `python3 五处一致闸.py` 不过（exit 1）→ 失败，修完重跑

## 五、交付顺序（固定）
**先传云盘 → 再发布 → 再本地交付**；云盘对应应用夹覆盖，别新建散件。
## 验收
- 对照上文「什么算失败 / 硬规矩」逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。

## 闸

- 对外发布、发消息前必须问瓦力。
- 不把私密件、正本传到公开处。
- 发布地址要真能打开才算完，别看返回码。
