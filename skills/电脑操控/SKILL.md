---
name: 电脑操控
display_name: "电脑操控"
description: "任何要操作 Windows 桌面软件、浏览器、鼠标键盘的任务优先用本技能（含「点一下」「帮我操作」「自动化」「浏览器自动化」）：先后台命令/API → 桌面走 agent-desktop 无障碍树 → 网页走 Playwright 结构快照 → 最后才截图；禁止一上来用 computer_use_tool 截图猜坐标。要操作电脑桌面、开应用、点界面时用。"
---

# 电脑操控

**一句话：能后台就后台；必须点界面时，桌面软件走 `agent-desktop` 无障碍树，网页走 Playwright 结构快照；先读结构再动作，做完回读验证。**

## 优先级（必须按这个顺序）

1. **后台命令 / API / 脚本 / 文件直改**：能不做界面就不做。
2. **桌面软件**：`agent-desktop`（`list-windows` → `snapshot` / `find` → 动作 → 回读）。
3. **网页**：Playwright MCP 结构快照（`assets/pw_mcp.py`）。
4. **最后才用截图**：`computer_use_tool` / `cu` 只在纯像素界面、无无障碍树、或最终视觉验收时用。
5. **单步 60 秒没进展就停**：换通道，不在截图循环里绕。

## 怎么用

1. 先切到「我的电脑」（Windows）环境，每次先设状态根：
   ```powershell
   $env:AGENT_DESKTOP_HOME = "C:\Users\Administrator\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\agent-desktop-home"
   ```
2. **桌面软件**：
   ```powershell
   agent-desktop list-windows --app notepad.exe
   agent-desktop launch notepad --arg "C:\...\test.txt"
   agent-desktop snapshot --app notepad.exe --compact
   agent-desktop find --app notepad.exe --name "保存" --role button
   agent-desktop type '@<snapshot_id>:e1' "要输入的字"
   agent-desktop snapshot --app notepad.exe --compact
   ```
   - PowerShell 里 ref 必须加单引号：`'@s8f3k2p9:e1'`，裸 `@` 会被当 splatting。
   - 连续多步用 `batch`，等界面用 `wait --element ...` / `--wait-for ...`，不要 `Start-Sleep` 瞎等。
   - `snapshot` 太大时加 `--compact`、`--skeleton`、`-i`，或直接用 `find`。
3. **网页**：
   ```powershell
   python "<技能目录>\电脑操控\assets\pw_mcp.py" navigate=https://example.com snapshot "click=e13|Learn more" snapshot
   ```
4. **常用动作**：`snapshot`、`find`、`get`、`is`、`click`、`double-click`、`right-click`、`type`、`set-value`、`clear`、`select`、`toggle`、`scroll`、`press`、`hover`、`drag`、`mouse-click`、`mouse-wheel`、`focus-window`、`maximize`、`close-app`、`clipboard-get/set`、`batch`、`wait`；完整列表 `agent-desktop --help`。
5. 只有 `agent-desktop` 明确不支持或拿不到界面结构时，才退回 `computer_use_tool` 截图/坐标；并在动手前说一句为什么必须截图。

## 硬规矩

- **先快照/查找，后动作，动作后回读**；ref 只属于当前快照，界面变了会 stale。
- **别一上来就 `computer_use_tool` 截图点坐标**；那是最后手段，不是默认路径。
- **别动瓦力正在编辑的内容**：测试加 `--arg <独立测试文件>` 开新标签；收尾还原并只关自己的标签。
- **快照和窗口列表可能含私人内容**（聊天、链接、文档），不要整段贴出或上传；脚本里只摘需要字段。
- `browser_click` / `browser_snapshot` 的目标参数名是 `target`，不是 `ref`。
- `--isolated` 与 `--user-data-dir` 不能同时用。
- 不默认开放全量桌面权限/删除文件/改系统设置；只开测试目录和无害应用。

## 验收

`list-windows` 找到目标 + `snapshot`/`find` 拿到 ref + 动作返回 `delivered_verified` + 回读内容一致；纯视觉验收才截图。

## 细节

- 路径、配置 JSON、实测记录、踩坑：`references/实测与踩坑.md`
- Playwright stdio 调用脚本：`assets/pw_mcp.py`
## 闸

- 删文件、装软件、付费、对外发消息之前先问一句；没授权不动。
- 不许只凭截图就报「操作成功」，要以界面上真实变化为证。
- 装完必须把应用打开、切前台、确认界面可用。
