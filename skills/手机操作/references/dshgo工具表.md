# DSH Go 手机工具表（抄自开源仓 DSH Go v1.3.0 PhoneToolCatalog.kt）

原实现：Android 无障碍服务（读节点树、performAction 点、dispatchGesture 滑、截图+本地 OCR）+ 可选 Shizuku/adb shell。工具固定 15 个。这里换成本机 adb 等价命令（需手机开无线调试）。

| 工具 | 作用 | adb 等价 |
|---|---|---|
| apps | 列可打开应用 | `adb shell pm list packages -3` |
| open | 开 App 或链接 | `adb shell monkey -p <包名> 1`；链接 `am start -a android.intent.action.VIEW -d <url>` |
| screen | 读当前屏元素（编号+坐标） | `adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml`（text/content-desc + bounds） |
| screenshot | 截图 | `adb exec-out screencap -p > s.png` |
| tap | 点元素编号 / 坐标 | `adb shell input tap <x> <y>`；长按 `input swipe x y x y 600` |
| type | 输入文字（替换原内容） | 先点输入框 → `adb shell input text <英文/URL编码>`；中文用剪贴板粘贴 |
| scroll | 滚动 | `adb shell input swipe x y x y2 300` |
| key | back/home/recents/notifications | `input keyevent 4/3/187/83` |
| tap_xy | 按截图坐标 tap/long/swipe | `input tap` / `input swipe x y x y 600` / `input swipe x y x2 y2 300` |
| intent | 闹钟/计时/日历/拨号/短信草稿/分享/导航/设置 | `am start -a android.intent.action.DIAL -d tel:...` 等 |
| clipboard | 读写剪贴板 | `cmd clipboard set-text` / 前台粘贴 |
| notify | 发通知 | `cmd notification post` |
| android_shell | 执行 sh | `adb shell <cmd>`（需 Shizuku 或自连 ADB） |
| collect | 自动翻页收集列表 | 循环 dump+swipe+去重 |
| diagnostics | 自检 | `adb shell getprop` 等 |

## 先决
- 手机：设置 → 开发者选项 → 无线调试（开）；电脑和手机同一 Wi-Fi。
- 连：`adb pair <ip:配对端口> <配对码>` 再 `adb connect <ip:调试端口>`；连上后 `adb devices` 能看到。
- adb 路径（我的电脑）：`C:\Program Files (x86)\pcsuite\adb_41\adb.exe`。
