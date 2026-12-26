---
name: 封装苹果
display_name: "封装苹果"
description: "把网页/小工具封装成 iPhone 可用的应用（PWA 加到主屏幕、AltStore/SideStore 自签 ipa、或上架 App Store），用户说「封装苹果」「做个 iOS 版」「苹果也来一个」时用。"
---

# 封装苹果

**一句话：首选 PWA 加到主屏幕（零成本不过期）；要真 App 就走自签 ipa；上架必须真 Mac + $99/年账号。**

## 三条路（按省事排序）

1. **PWA 加到主屏幕（推荐）**：网页头里套 `references/pwa头.md` 的统一头（跟「封装电脑」同一段），Safari 打开 → 分享 → 「添加到主屏幕」，桌面出现独立全屏图标。不过期、不签名、不用电脑。
2. **自签 ipa（AltStore / SideStore / Sideloadly）**：
   - 免费 Apple ID：签出来 **7 天**过期，手机+电脑同 Wi-Fi 用 AltStore 自动续签（不用点）；SideStore 可手机自续。
   - 付费开发者账号 $99/年：签出来 **1 年**。
   - 巨魔商店 TrollStore：靠系统漏洞，**永久**，但挑 iOS 版本。
   - 企业证书：能挂几个月，被苹果封就全挂，不稳。
3. **上架 App Store**：要真 Mac + Xcode + 开发者账号；壳用 Swift WKWebView 或 Capacitor。**云主机是 Linux，编不了 iOS 包**，只能用 Mac 或云 Mac。

## 硬规矩

- 别人说「能用几个月」：多半付费账号/巨魔/企业证书，先问清哪种再答应。
- 自签要用户自己的 Apple ID 密码 + 双重验证，伊娃不代管、不保存密码，让瓦力自己输。
- 自签工具名：AltStore（AltServer 在电脑）、SideStore（免电脑）、Sideloadly（电脑拖入）、TrollStore（巨魔）——用户说「一串英文字母、App Store 不收的软件在那签名」= 这一挂。
- 苹果壳的界面规范：安全区 `viewport-fit=cover`、深色 `theme-color` 跟页底一致（见统一头）。

## 验收

能装到 iPhone 桌面、点开是全屏独立窗口、不过期；自签的写清到期日和续签方式。

## 文件

- `references/pwa头.md` —— iOS 主屏幕 PWA 头片段（同 `16_账/_pwa.py`）
- `references/坑.md` —— 自签对比表、工具、限制