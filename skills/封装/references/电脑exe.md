---
name: 封装电脑
display_name: "封装电脑"
description: "把网页/HTML/小工具封装成 Windows 电脑软件（.exe 或桌面应用），或说「封装电脑软件」「打成 exe」「做个 Windows 版」时用。"
---

# 封装电脑

**一句话：网页 → Electron 壳 → Windows .exe；不想装环境就走 PWA/Edge 应用，零打包。**

## 怎么用

1. **要真 .exe（推荐，Electron）**：把 `assets/` 里的 `package.json`、`main.js` 拷进工程，网页放进 `www/index.html`；跑 `bash assets/build_win.sh`（云主机 Linux 上能交叉出 win32 包，不用 Wine），产物在 `dist/<名字>-win32-x64/` + 同名 zip。
2. **要最省事（PWA）**：页面头里塞 `references/pwa头.md` 那段统一头，用 Chrome/Edge 打开 → 「安装为应用 / 创建快捷方式」，桌面就多一个独立窗口的 App 图标，不打包、不签名。
3. **交付**：zip 传飞书云盘 `lark-cli drive +upload` → `present_files`；单文件太大就只给 zip 链接。

## 硬规矩

- 云主机：node 22 在 `/opt/nodejs/22/bin`；交叉打 win32 包用 `@electron/packager`，**不要**在下 Linux 上打 mac 包。
- 产物必须能双击打开：打完后在 Windows 上首次运行若被 SmartScreen 拦，属正常（没买代码签名证书），跟瓦力说一句就行。
- 网页要离线可用：全部资源放 `www/`，`main.js` 用 `loadFile`，别 `loadURL` 外网。
- 壳里默认禁 `nodeIntegration`、开 `contextIsolation`。
- 效果图/界面预览用 HTML + chromium 截图，不调生成模型。

## 验收

zip 解开能直接运行；窗口标题、图标、尺寸对；断网也能开。

## 文件

- `assets/package.json` / `assets/main.js` —— Electron 壳最小模板（改 `NAME` 和窗口尺寸即可）
- `assets/build_win.sh` —— 交叉打包 + 压缩
- `references/pwa头.md` —— 免打包 PWA 头片段与用法（已有现成脚本：`16_账/_pwa.py`）
- `references/坑.md` —— 路径、坑、交付

## 闸

- 删、改、覆盖前先备份，删前问。
- 花钱的动作先问。
- 动系统层（注册表/计划任务/驱动）走专家模式。
