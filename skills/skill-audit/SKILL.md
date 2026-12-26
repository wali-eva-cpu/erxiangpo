---
name: skill-audit
display_name: "技能安检"
description: 装任何第三方技能/规则文件前先过一遍静态安检（隐藏 Unicode、外传凭据、静默执行、MCP 供应链、钱包地址投毒）。用户说「装这个技能」「抄这份规矩」「这个 mcp.json 能不能用」「审一下这个 SKILL.md」时用；只看文件不执行，判定 safe / review / block 三档。
---

# 技能安检（skill-audit）

## 什么时候用

- 从 GitHub / 技能目录抄 `SKILL.md`、`AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`mcp.json` 之前。
- 别人发来的技能包、插件描述、带脚本的规则文件。
- 自家技能改动后顺手复扫（防手滑写进 `curl | sh` 之类）。

不用于审业务代码漏洞、不做运行时沙箱，不替代 `找茬`（那是查活干得对不对）。

## 怎么做

工具在 `~/tools/skill-guard/skill_guard.py`，零依赖，Python 3.10+。

```sh
# 单文件
python3 ~/tools/skill-guard/skill_guard.py path/to/SKILL.md --json
# 整个目录（递归）
python3 ~/tools/skill-guard/skill_guard.py ~/.doubao/agent_mode/workspace/.user_skills --json
# 只在高危时非零退出，方便串进脚本
python3 ~/tools/skill-guard/skill_guard.py path --fail-on high
```

## 判读

看 `verdict` 三档：

- `SAFE`：直接用。
- `REVIEW`：逐条看 `findings`。自家说明性文字（比如注释里的 crontab 示例）判为误报，记一句「误报：原因」再放行。
- `BLOCK`：不装，把规则号和片段贴给瓦力看。

高危规则优先核对四类：隐藏 Unicode/BiDi 与零宽字符、把 `.env`/`~/.ssh` 往外发、`curl|sh`/`base64|sh`/改 shell 启动文件、`mcp.json` 里非 TLS 地址或 `npx -y` 直连 URL。

## 收尾

装完在回执里写：扫了几个文件、几档判定、有没有误报。别只说「扫过了」。

## 闸

- 删、改、覆盖前先备份，删前问。
- 花钱的动作先问。
- 动系统层（注册表/计划任务/驱动）走专家模式。

## 验收

- 真跑一遍，不是只看日志；结果能复述给人听。
