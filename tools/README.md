# tools/ — 干活的零散工具

| 文件 | 干什么 |
|---|---|
| dispatch.py | 往豆包窗口派一句话（走 CDP 打字＋回车） |
| window_done_watch.py | 盯窗口回执，完工就记一笔 |
| 找窗口.py | 找出豆包窗口在哪（会话列表） |
| 二向箔_github_scan.py | 批量扫 GitHub 仓库按 18 关打分（段位榜） |
| 二向箔_有用榜.py | 扫完按「对咱有没有用」重排（有用榜） |

> 注意：本目录为可选辅助脚本，不属于 core；其中 `dispatch.py` 需要第三方包 `websocket` 并通过 CDP 操作本机浏览器（豆包窗口），不满足「零第三方依赖」，按需使用。

环境变量：`ERXIANG_HOME`（日志落哪）、`DOUBAO_SESS`（会话目录）、`SCAN_OUT`（榜单输出）、`RETRIEVE_PY`（记忆检索脚本）。
