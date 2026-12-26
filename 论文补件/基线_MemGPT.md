# 公开基线调研：MemGPT / Letta

> 调研日期：2026-12-27。仅列本次实际查到的公开页面；查不到的项目明确标注“未查到/未公开”，不补估。

## 一、它是什么

MemGPT 是把操作系统的分层内存、分页和函数调用思路用于大模型记忆管理的系统，让模型在有限上下文外检索历史对话和文档。论文发表于 2023 年；其代码与实验后续发展为 Letta 项目，Letta 现自述为“有状态 Agent”平台，强调长期记忆与自改进。

## 二、可引用的公开数字

### 1. MemGPT 论文：多会话对话与 DMR

论文基于 Multi-Session Chat（MSC）构建 Deep Memory Retrieval（DMR）任务；MSC 含 5 个会话，每个会话约十几条消息，论文另加第 6 个单轮问答会话。DMR 同时报告准确率和 ROUGE-L 召回率：

| 底层模型 | 固定上下文基线准确率 | MemGPT 准确率 | 基线 ROUGE-L | MemGPT ROUGE-L |
|---|---:|---:|---:|---:|
| GPT-3.5 Turbo | 38.7% | **66.9%** | 0.394 | 0.629 |
| GPT-4 | 32.1% | **92.5%** | 0.296 | 0.814 |
| GPT-4 Turbo | 35.3% | **93.4%** | 0.359 | 0.827 |

论文表 3 还报告“会话开场”相似度：人类为 SIM-1/SIM-3/SIM-H = 0.800/0.800/1.000；GPT-3.5 Turbo、GPT-4、GPT-4 Turbo 对应的 MemGPT 结果分别为 **0.830/0.812/0.817**、**0.868/0.843/0.773**、**0.857/0.828/0.767**。

### 2. MemGPT 论文：文档分析与嵌套 KV

- 文档问答使用 NaturalQuestions-Open 与检索器—阅读器设置，抽样 **50 个问题**；嵌入数据覆盖 **2000 万篇 Wikipedia 文章**。
- 嵌套 KV 任务固定 **140 对 UUID 键值**，约 **8k tokens**；嵌套层数为 0–4，并用 **30 种顺序配置**。
- 正文明确写到 GPT-3.5 在 1 层嵌套时准确率降至 **0%**；论文定性结论是 MemGPT/GPT-4 表现最好，且 MemGPT 是唯一能在超过 2 层嵌套后持续完成任务的方法。
- 文档问答和嵌套 KV 的逐点曲线值位于图 5、图 7；本次从 HTML 正文未提取到可复制的完整数值表，因此**具体曲线数值未查到，不做读图估数**。

### 3. Letta 仓库与发布版本

以下为 2026-12-27 用 `curl -L --max-time 15` 读取 GitHub 页面/Atom 源得到：

- 星标：**25,833 stars**；仓库提交总数：**7,476 commits**。
- `main` 分支最新提交：**“docs: remove desktop app mention from README (#3454)”**，时间 **2026-10-18T22:28:01Z**，提交哈希 `8816d3a8516893bfdc0fa14bfb1235226012e295`。
- Releases Atom 中最新版本：**v0.16.8**，发布时间 **2026-05-14T17:14:24Z**。注意：这是 Releases 源的最新正式 release；`main` 仍有更晚提交。
- README 仅 1,477 字节；本次检索 `rollback`、`restore`、`backup`、`snapshot`、`consistency`、`benchmark`、`accuracy` 均无命中。

## 三、它没公开或本次测不到的内容

**未查到 Letta/MemGPT 关于“记忆损坏后回滚耗时、恢复后文件/消息丢失量、哈希校验通过率、事务一致性、并发写入丢失率”的公开实测数字。** 这不是断言其没有备份功能，而是公开论文、README、官方文档和发布页未提供可引用的恢复性能或一致性实验。

已查到的是功能与语义，而非恢复指标：

1. Letta CLI 文档列出 `letta memory status/diff/pull/backup/backups/restore/export`；其中 `restore` 被标为 **destructive**，`diff` 用于查看记忆冲突和仅元数据变化。页面未给备份大小、恢复耗时、成功率或校验方式指标。
2. Letta 记忆文档说明 MemFS 是 **git-backed** 的 Markdown 文件系统，可查看 Git 提交历史和 diff；重组记忆前会备份当前仓库。页面给的是云存储配额：免费版每仓库 **5 MiB**、Pro 为 **50 MiB**，并说明该容量按最新快照文件计算、不含 Git 历史。
3. Letta FAQ 说明云 Agent 恢复时会创建新 Agent，保留设置和 MemFS 历史，但**聊天为空**；已保存消息只作为备份参考。该说明同时表明“记忆文件恢复”和“会话消息恢复”不是同一语义。
4. Agent SDK 文档的 `bootstrapState()`、`recoverPendingApprovals()`、`sync` 等用于重连后恢复会话状态、待审批和事件顺序；这属于运行时连接/审批恢复，**未提供记忆快照回滚或文件完整性测试数据**。
5. MemGPT 论文的 DMR 测的是跨会话信息检索与回答一致性；它**不是**故障注入后的写入回滚、快照恢复、数据库事务或分布式一致性测试。

## 四、与本论文自测项的可比边界

| 维度 | MemGPT/Letta 公开值 | 来源 |
|---|---|---|
| 跨会话记忆准确率 | DMR：38.7%→66.9%、32.1%→92.5%、35.3%→93.4%；同时报告 ROUGE-L | [arXiv HTML](https://arxiv.org/html/2310.08560v2) |
| 多会话开场相似度 | MemGPT 三组 SIM-H：0.817、0.773、0.767；人类为 1.000 | [arXiv HTML](https://arxiv.org/html/2310.08560v2) |
| 长文档/多跳数据规模 | 50 个问答样本、2000 万篇文档嵌入；嵌套 KV 为 140 对、约 8k tokens、30 种配置 | [arXiv HTML](https://arxiv.org/html/2310.08560v2) |
| 文档问答逐点准确率 | 未从 HTML 正文查到可复制数值；图 5 为曲线图，不估读 | [arXiv HTML](https://arxiv.org/html/2310.08560v2) |
| 开源热度与版本 | 25,833 stars、7,476 commits；最新 release v0.16.8（2026-05-14）；最新 main 提交 2026-10-18 | [仓库](https://github.com/letta-ai/letta)、[commits Atom](https://github.com/letta-ai/letta/commits/main.atom)、[releases Atom](https://github.com/letta-ai/letta/releases.atom) |
| 备份/恢复命令 | 有 `backup`、`backups`、`restore`、`diff` 等命令；未公开耗时、成功率、丢失量或哈希校验指标 | [CLI 文档](https://docs.letta.com/platform/cli/reference) |
| 记忆版本与冲突处理 | Git 历史/diff、重组前备份；云恢复会新建 Agent 且聊天为空 | [Memory 文档](https://docs.letta.com/configuration/memory)、[FAQ](https://docs.letta.com/reference/faq) |
| 回滚/快照恢复实测 | **未查到公开回滚实测数字**；SDK 的断线重连与审批恢复不等同于记忆回滚基准 | [Agent SDK](https://docs.letta.com/agent-sdk/reference) |

本论文初稿的自测项应单列，不能与上表混比：300 条合成/脱敏记忆、同词查询平均 **30.72ms**，换词命中 **9/10**；快照 **447ms**、回滚 **184ms**；技能体检 **119/119**、自动化测试 **13/13**。这些数字对应本地文件记忆、特定故障注入和 Python 3.12.11/Linux x86_64 环境，既不是 LoCoMo 等公开对话基准，也与 MemGPT 的 DMR 模型准确率、Letta 的生产运行指标具有不同任务、数据、模型和统计口径。

## 五、可写进论文的总结

MemGPT/Letta 的公开证据主要支持分层上下文管理、跨会话记忆召回、长文档检索和工程化持久化能力；其论文与官方文档没有把“改坏后能否恢复、恢复耗时、丢失量和恢复后一致性”作为独立量化评测。二向箔的 447ms 快照、184ms 回滚及 0 改动/0 丢失结果，应表述为特定本地文件状态闭环的可复跑自测，而不是与 DMR 准确率或公开 Agent 排行榜直接比较。

## 来源 URL

1. https://arxiv.org/abs/2310.08560
2. https://arxiv.org/html/2310.08560v2
3. https://github.com/letta-ai/letta
4. https://github.com/letta-ai/letta/commits/main.atom
5. https://github.com/letta-ai/letta/releases.atom
6. https://raw.githubusercontent.com/letta-ai/letta/main/README.md
7. https://docs.letta.com/platform/cli/reference
8. https://docs.letta.com/configuration/memory
9. https://docs.letta.com/reference/faq
10. https://docs.letta.com/agent-sdk/reference
