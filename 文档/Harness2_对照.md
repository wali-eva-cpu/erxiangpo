# Harness² 对照：拿 Google 的尺子量二向箔

> 2026-12-27 实测 · Google Research `google-research/harness2`（Apache-2.0，33.6k★）
> 一句话：Harness² 是「给 agent 改套具」的框架；本篇只做两件事——真装真跑一次、拿它的八组件给二向箔打分。

## 1. 真装真跑一次（本地 demo，不调模型、不花钱）

在本机（2 核 / 3.9 GiB / 无 GPU，Python 3.12 + uv）实测：

```bash
git clone --depth 1 https://github.com/google-research/harness2
uv venv --python 3.12 .venv && . .venv/bin/activate
uv pip install -e '.[render]'
harness2-demo --output runs/demo --k 2
```

结果（`runs/demo/demo.json`）：

| 项 | 数 |
|---|---|
| 任务 | 2 个（ledger-1、ledger-2），done 2 / failed 0 |
| 执行次数 | 28 |
| editor 调用 | 32 |
| 经验沉淀 | 第 1 个任务后 library 从 agg 0 / seq 0 → agg 1 / seq 1（第 2 个任务用上了） |

> 结论：能装、能跑、不花钱；模型版 benchmark（JobBench/LAB/WorkBuddy-Bench）要 Vertex AI 凭证 + Node/Cloud CLI/Docker，本机没跑。

## 2. 拿它的八组件给二向箔打分

复跑：`python3 core/体检/八组件自查.py`

| Harness² 组件 | 二向箔对应 | 状态 |
|---|---|---|
| 系统提示词 | `二向箔_总纲.md` + `README.md`（门口牌子） | ✓ |
| 护栏 | `core/护栏/护栏.py`（要审批的动作）+ `core/护栏/停机开关.py` + `core/账本/账本.py`（日预算） | ✓ |
| 记忆 | `core/记忆/记忆.py`（四层 + 来源 / 有效期 / 遗忘） | ✓ |
| 工具说明 | `tools/README.md` | ✓ |
| 子代理 | `tools/dispatch.py`（派活） | ✓ |
| 技能 | `skills/`（158 个文件夹，体检 119/119） | ✓ |
| 脚本 | `core/守夜/守夜.py` + `core/回滚/回滚.py` | ✓ |
| 插件 | `定时/挂守夜.py` + `install.sh`（外挂定时、一键上手） | ✓ |

合计：**✓8 ◐0 ✗0**。

## 3. 谷歌没写、我们照别人抄的（2026-12-27 已落地）

| 抄谁 | 抄了什么 | 落在哪 |
|---|---|---|
| Zep / MemEvolve | 记忆带**来源** + **有效期**，过期不算数；**忘**（删掉不该记的）、**清理**（清过期） | `core/记忆/记忆.py`（`--源` `--有效` `忘` `清理`） |
| Omega / lmmslab harness | **花费账本 + 日预算**，超了亮红 exit 2 | `core/账本/账本.py` |
| Omega / lmmslab harness | **权限边界**：发消息/删除/付钱/改正本 要审批，当天有效 | `core/护栏/护栏.py` |
| Ouroboros | **一票停机**（人一句话叫停，守夜看到就不干活） | `core/护栏/停机开关.py` |
| Ouroboros | **改核心前先审**（列出改过谁、丢了谁，再动手） | `core/回滚/回滚.py 审` |

## 4. 边界（没抄的）

- 它的 Propose–Probe–Compose 递归优化、improvement harness 是模型级自改：二向箔**没有**模型自己改套具的循环（人改 + 守夜 + 回滚兜底）。
- 它面向 coding / 办公 benchmark；二向箔面向本地陪伴 + 自用闭环，**不追榜单**。