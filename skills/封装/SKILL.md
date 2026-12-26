---
name: 封装
display_name: "封装APK"
description: "把网页/HTML/小工具封装成 App：安卓 APK、Windows exe、iPhone 应用（PWA/自签 ipa）都走这一个。用户说「封装」「封装 APK」「打个包」「重打一下」「出个包」「做个壳」「打成 exe」「封装苹果」「做个 iOS 版」时用。"
---

# 封装APK

**一句话：aapt2 → javac → d8 → zipalign → apksigner，五步出一只签名 APK。**

## 怎么用

1. **新壳**：把 `assets/build.sh` 复制到自己工程的 `build.sh`，改顶部六个变量（包名、App 名、assets 目录、keystore、keystore 密码、清单路径）。
2. **打**：`cd 工程 && VERSION_NAME=x.y.z VERSION_CODE=NN bash build.sh`，版本号**必须比上一版大**。
3. **验**：`python3 references/闸.py dist/xxx.apk` → 退出码 0 才算好包。
4. **交**：传飞书云盘 `lark-cli drive +upload` → `present_files` 给瓦力；「我的世界」走 `push_update.sh` 推更新站。

## 硬规矩

- **不用 Gradle**。SDK：`/home/user/android-sdk`（`build-tools/34.0.0` + `platforms/android-34/android.jar`）；JDK 17：`/home/user/android-build/jdk17`。
- **版本号两处都改**：`AndroidManifest.xml` 里的 `versionCode/versionName`（aapt2 的 `--version-*` 对已有属性不生效）；`versionCode` 只增不减。
- **50KB 以下不是 APK**（假包闸，见 `references/闸.py`），打包脚本最后必过闸。
- **改 WebView 壳必看 `references/坑.md`**：半年来踩过的登录态被旧 cookie 顶掉、图标间距不均、返回键层级、状态栏跟底色不同步，一条条对。
- 演示图/效果图用 HTML + chromium 截图，不调生成模型。

## 验收

`apksigner verify` 通过 + 闸脚本退出码 0 + 装到手机能打开。

## 三端分工
- 安卓 APK → 本文件（封装APK 旧名）
- Windows exe → `references/电脑exe.md`，模板在 `assets/电脑/`，细节在 `references/电脑/`
- 苹果 iOS → `references/苹果ios.md`，细节在 `references/苹果/`

## 文件

- `assets/build.sh` —— 通用打包骨架（五步 + 验签 + 过闸）
- `references/闸.py` —— 出包闸（体积/classes.dex/AndroidManifest）
- `references/坑.md` —— 工具链、密钥、踩过的坑、发版与交付

## 脚本

`scripts/格距体检.sh`。用法：`sh 格距体检.sh` → 打 APK 前的格距闸。
