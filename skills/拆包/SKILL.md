---
name: 拆包
display_name: "拆包"
description: "要拆开一个 APK 看它怎么做的（Java/资源/Manifest/签名/动态 hook）时用。"
---

# 拆包

**一句话：把 APK 拆成人能读的东西，先看入口再说改不改。**

## 怎么用
1. Java 层：`~/tools/jadx/bin/jadx -d <输出目录> --no-res <apk>`（1.5.5 已装）
2. 资源与 Manifest：`java -jar ~/tools/apktool/apktool.jar d -f -s <apk> -o <输出目录>`（3.0.2 已装，`-s` 保留原始资源更快）
3. 先看：`package="…"`、`MainActivity`、登录/网络/加密/WebView 相关类；再看 `res/values/strings.xml`、`lib/**/*.so`
4. Java 读不懂或混淆重，才切 smali；核心逻辑在 `.so` 就别死磕 Java
5. 要改：`apktool b` 重建 → 重签名（要先问）。动态看行为：frida（只在自己设备、只对自己授权的包）
6. 输出四句：入口组件｜逻辑在哪层（java/smali/so）｜敏感点（登录/签名/root/SSL）｜改了什么

## 闸
- 只拆自己打的包、开源 APK、明确授权的样本；别人的商业 App 不拆、不破、不去版。
- 不带外部的 eval/exec hook 脚本，要动态 hook 时脚本自己写、先给瓦力看。
- 改包重签名、装到别人设备：先问。

## 验收
能说出「这包怎么启动、关键逻辑在哪、敏感点在哪」三件事；说不出来就是没拆透，别下结论。

细表和 Frida/smali 做法见 `references/原技能_apk-reverse.md`（上游 zhaoxuya520/reverse-skill，MIT）。
