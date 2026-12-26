---
name: 包体检
display_name: "包体检"
description: "打完 APK、推更新站之前用：核对包名、versionCode、签名指纹，别让老用户装不上。打完 APK、推更新站之前核对包名/versionCode/签名时用。"
---

# 包体检

**一句话：出包必做三比——包名、versionCode、签名指纹，跟上一版比。**

## 怎么用
1. 解 Manifest：`java -jar ~/tools/apktool/apktool.jar d -f -s <新apk> -o /tmp/pk` → grep `package=` / `versionCode` / `versionName`
2. 签名：`keytool -printcert -jarfile <新apk>` → 记 `SHA256: …`（v1 证书指纹；v2/v3 包同签则同证书）
3. 拿上一版（dist/ 里旧 APK，或发版记录.json 的 md5/版本）同样跑一遍
4. 三比：
   - 包名 **必须一样**（变了＝另一个 App，老用户装不上）
   - versionCode **必须 +1**（不增＝不覆盖安装）
   - 签名 SHA256 **必须一样**（变了＝升级失败、得卸了重装）
5. 全对才 `push_update.sh`；任一不对，停，先问瓦力

## 闸
- 只读不签、不改包；体检不过不许推更新站。
- 签名变了是红线（老用户全废），除非瓦力明确要换签名并接受重装。

## 验收
给出三行对比（旧 → 新），全「一致/+1」才算过。
包体检过了还不算收尾：推站/推商店后必须再跑 `python3 16_账/android_stable/五处一致闸.py`（总表 = 本地 APK = 更新站 = 商店 = 线上 md5），exit 0 才算交。

依据见 `references/原技能_签名一致性审计.md`（上游 AAS，CC-BY-4.0）。
