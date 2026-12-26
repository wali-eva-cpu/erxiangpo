---
name: 我的世界
description: 改「我的世界」桌面（图标、文字、格子、壁纸、样式、逻辑）时用。用户说「改桌面」「换图标」「格子太大」「加一格」「打 APK」「推上去」时触发。铁律：改桌面必须重打 APK 并推更新站，只发网页不算交付。不用于改账本数据、不用于改别的应用。
---

# 我的世界 · 改桌面

**一句话：改界面 = 改 `16_账/入口.html` + 发网页 + 重打 APK + 推更新站。四步缺一步都算没做完。**

## 一、动手前
```bash
cd /home/user/Doubao/chats/38447226041612034
ls -l 16_账/入口.html            # 看修改时间，别拿旧底稿盖新内容
grep -n "PAGE_STAMP\|VERSION_TAG" 16_账/入口.html | head   # 记下当前版本戳
```

## 二、四步（照抄）
```bash
# 1) 改页面（只改 16_账/入口.html），并把 PAGE_STAMP / VERSION_TAG 改成同一个新号
# 2) 发网页（手机重开就是新的）
lark-cli apps +deploy --file-path ./16_账/入口.html --app-id app_17m2y5egdkm

# 3) 出包（versionCode 必须 +1；_格距体检.py 是闸，尺寸跑偏会拒绝出包）
cd 16_账/android_stable
VERSION_NAME=x.y.z VERSION_CODE=NN bash build.sh

# 4) 推更新站（老用户手机弹「有新版本」）
bash push_update.sh dist/我的世界_vx.y.z.apk x.y.z NN "这次改了什么"
```

## 三、必须遵守
- 正本只有 `16_账/入口.html`；**不在 APK 里改、不在截图里改、不用线上抓回来的副本出包**。
- 版本号两边一致：HTML 里的 `PAGE_STAMP`/`VERSION_TAG` 和 `VERSION_NAME` 同号。
- `versionCode` 只增不减，同号或更小安卓不给覆盖安装。
- 打包前会自动跑尺寸体检，报错就回去改尺寸，别绕过。

## 四、什么算失败
- 只改了网页、没重打 APK，或只出了包、没推更新站 → 失败
- `versionCode` 没涨 → 失败
- 用副本出包、出现两个版本打架 → 失败
- 手机上「设置 → 版本与更新」的页面来源不是「线上最新」→ 没发上去

## 五、查证
- 页面源与壳：`16_账/入口.html`、`16_账/android/`
- 打包说明：`00_规矩与卷首/说明_我的世界_拼装.md`
- 变更记录：`12_清单与回执/变更记录_我的世界.md`
## 验收
- 对照上文「什么算失败 / 硬规矩」逐条过；交前拿出真实证据：文件路径、命令输出或链接。没证据不说完成。
