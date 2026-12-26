# 公开基线调研第二路：Mem0

核查日期：2026-12-27。以下只记录公开网页/论文可核实内容；论文未给的指标明确写“未公开/未查到”。

## 一、它是什么

Mem0 是面向 AI Agent 的长期记忆层：从对话中抽取事实，再通过相似记忆检索和更新操作形成记忆库；`Mem0^g` 是其图记忆版本，把实体和关系存为有向带标签图，论文实现中使用 Neo4j。[S1][S2]

论文为 arXiv:2504.19413v1《Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory》，2025-04-28 提交。[S1]

**版本口径：**论文描述的是 2025 年 4 月版本的抽取/更新流程；核查日的 `main` 分支 README 有“single-pass ADD-only extraction、no UPDATE/DELETE”的迁移说明，但官网概念页仍写默认 `infer=True` 流程可决定 `ADD/UPDATE/DELETE` 或不操作。二者存在文档口径差异，引用论文数字时不要直接等同于核查日开源代码行为。[S6][S9]

## 二、可引用公开数字

### 1. LOCOMO 评测设置

| 维度 | Mem0 公开值 | 来源 |
|---|---|---|
| 数据集规模 | 10 段 extended conversations；每段平均约 600 轮对话、约 26,000 tokens；每段平均约 200 个问题。论文只说这些对话分布在多个 sessions，**未给总 session 数或题目总数的精确合计**。 | [S2] |
| 问题类别 | single-hop、multi-hop、temporal、open-domain；原 adversarial 类因缺少标准答案被排除。 | [S2] |
| 模型与参数 | 抽取、更新、回答等语言模型操作均使用 **GPT-4o-mini**；嵌入模型论文原文写作 `text-embedding-small-3`。默认 temperature=0（另有说明的实验除外）。 | [S2] |
| Judge | 使用独立的“more capable LLM”做 LLM-as-a-Judge；**论文正文未披露该 judge 的具体模型名**。每个方法在完整数据集上独立跑 10 次，报告均值±1 个标准差。 | [S2] |
| 检索/生成计时 | search latency 指记忆或文本块检索耗时；total latency 含检索与 LLM 答案生成。 | [S2] |

### 2. 分类别 F1、BLEU-1、J

数值顺序均为 **F1 / BLEU-1 / J**；J 的±值来自论文表 1。[S2]

| 问题类别 | Mem0 | Mem0^g |
|---|---|---|
| Single-hop | 38.72 / 27.13 / **67.13±0.65** | 38.09 / 26.03 / 65.71±0.45 |
| Multi-hop | 28.64 / 21.58 / **51.15±0.31** | 24.32 / 18.82 / 47.19±0.67 |
| Open-domain | 47.65 / 38.72 / 72.93±0.11 | 49.27 / 40.30 / **75.71±0.21** |
| Temporal | 48.93 / 40.51 / 55.51±0.34 | **51.55 / 40.28 / 58.13±0.44** |

论文**没有给整体 F1/BLEU-1**；表 2 的整体质量指标是 Overall J。[S2]

### 3. 整体 J、延迟、token 与相对提升

| 维度 | Mem0 公开值（原文/原表） | 来源 |
|---|---|---|
| Overall J | Mem0 **66.88±0.15%**；Mem0^g **68.44±0.17%**；全上下文为 72.90±0.19%，OpenAI 记忆为 52.90±0.14%。 | [S2] |
| 相对 OpenAI 提升 | 摘要称 Mem0 的 J 相对 OpenAI 提升 **26%**。按表 2 整体均值计算为 `66.88/52.90-1≈26.42%`。 | [S1][S2] |
| 图版本差异 | 摘要称图记忆版相对基础版“around 2% higher overall score”；表 2 原始差为 **1.56 个百分点**，相对提升约 **2.33%**。图版在 temporal、open-domain 的 J 更高，但 single-hop、multi-hop 低于基础版。 | [S1][S2] |
| 总延迟 p50/p95 | Mem0：**0.708s / 1.440s**；Mem0^g：1.091s / 2.590s；全上下文：9.870s / **17.117s**。 | [S2] |
| 检索延迟 p50/p95 | Mem0：**0.148s / 0.200s**；Mem0^g：0.476s / 0.657s。 | [S2] |
| 相对延迟降幅 | 摘要写“**91% lower p95 latency**”；正文 4.3 节写 Mem0 约降 **92%**、Mem0^g 约降 **85%**。按表 2 数值计算分别约为 91.58%、84.87%。 | [S1][S2] |
| 检索上下文 token | Mem0 为 **1,764 tokens**，全上下文为 **26,031 tokens**；摘要称节省“more than 90% token cost”，按这两列计算约降 **93.22%**。论文定义该 token 数为检索后进入答案上下文的记忆/文本块 token，**不等同于包含记忆抽取、更新和图构建在内的全部 API 成本**。 | [S1][S2] |
| 记忆库体积 | 论文称每条对话的自然语言记忆平均约 **7k tokens**；图记忆约 **14k tokens**；Zep 图记忆超过 **600k tokens**。图构建最坏情况下“under a minute”。 | [S2] |

论文结论还称，在 single-hop、temporal、multi-hop 上相对各自最佳基线分别有 **5%、11%、7%** 的相对改进；该表述与分类别表的比较对象、口径需按原文结论段引用。[S2]

### 4. 官方仓库与发布信息

| 维度 | 核查日公开值 | 来源 |
|---|---|---|
| GitHub 星数 | **71,017 stars**（2026-12-27 从仓库页内嵌数据取得）。 | [S3] |
| 最近 main 提交 | **01e71093f862b7a76d83384433f7be3a955da06e**，提交时间 **2026-12-16T11:29:40Z**。 | [S4] |
| 最新 releases feed 条目 | Python SDK **v2.2.1**，更新时间 **2026-09-25T17:35:20Z**；同日还有 Node SDK **v3.3.1**，更新时间 **2026-09-25T17:36:35Z**。该 feed 同时包含多语言 SDK，不能把 v2.2.1 当作所有 SDK 的统一版本号。 | [S5] |

## 三、它没公开的

**未查到 Mem0 论文或本次核查的官方页面给出“回滚/快照恢复/备份恢复/存储一致性校验”的公开实测指标。**具体包括：恢复耗时、恢复前后丢失或改动条数、校验通过率、回滚成功率、损坏注入后的检出率、备份/恢复 RPO/RTO 等，均未在下列页面形成可引用数字。

论文确实把更新阶段描述为维护一致性：检索相似记忆后由 LLM 选择 `ADD/UPDATE/DELETE/NOOP`，并声称可维持知识库一致性和时间一致性；附录 B 给了更新算法。但这是**写入时的语义合并/冲突处理**，不是快照、哈希校验、损坏检出、事务回滚或灾难恢复实验。[S2]

本次查过的页面与关键词：

- arXiv 全文：检索 `rollback/backup/restore/recover/validation/consistency` 等；命中的是记忆更新、冲突删除和“maintain consistency”表述，未命中回滚实测表。[S2]
- GitHub README：未检出 `rollback/backup/restore/recover/consistency` 等词的实测内容；README 另有“no UPDATE/DELETE、memories accumulate、nothing is overwritten”的现行版本说明。[S6]
- 官方 FAQ、Features、Memory Types、Codex 集成页：介绍 `add/search/update/delete/delete_all`、用户/会话隔离和“Platform Consistency”等功能表述；未给回滚或恢复基准。Codex 页列出的是删除 API，不是恢复 API 实测。[S7][S8][S9][S10]

因此，严谨写法是：**“在本次核查的论文版本、README 及上述官方文档中，未公开回滚/恢复耗时与丢失量实测；不能据此断言 Mem0 的所有商业版、历史版本、部署方案或第三方集成都没有此类能力。”**

## 四、可写进论文的中性总结

Mem0 的公开证据主要集中在 LOCOMO 长期对话问答准确率、检索与端到端延迟、进入答案上下文的 token 数，以及记忆抽取/更新机制；其论文没有公开快照、校验、回滚、恢复和损坏检出的工程实测。因此，应把 Mem0 定位为“长期对话记忆、检索成本与问答质量”的公开基线，而把二向箔的检索毫秒数、快照/校验/回滚耗时、测试和体检结果定位为“记忆存储可恢复性与持续治理”的整环工程实测。两组指标的被测对象、数据集、模型、统计口径和故障注入方式不同，不能横向拼成“谁更准、谁更快”的单一排名；论文可表述为“Mem0 验证了记忆压缩与检索开销的收益，本研究补充其未覆盖的写入后校验、损坏恢复和一键回滚闭环”。

## 来源 URL

1. [S1] Mem0 arXiv 摘要页：<https://arxiv.org/abs/2504.19413>
2. [S2] Mem0 arXiv HTML 全文（v1）：<https://arxiv.org/html/2504.19413v1/>
3. [S3] mem0ai/mem0 GitHub 仓库：<https://github.com/mem0ai/mem0>
4. [S4] mem0 main 分支提交 Atom feed：<https://github.com/mem0ai/mem0/commits/main.atom>
5. [S5] mem0 Releases Atom feed：<https://github.com/mem0ai/mem0/releases.atom>
6. [S6] Mem0 README（raw）：<https://raw.githubusercontent.com/mem0ai/mem0/main/README.md>
7. [S7] Mem0 FAQ：<https://docs.mem0.ai/platform/faqs>
8. [S8] Mem0 Features：<https://docs.mem0.ai/features>
9. [S9] Mem0 Memory Types：<https://docs.mem0.ai/core-concepts/memory-types>
10. [S10] Mem0 Codex 集成与记忆 API 列表：<https://docs.mem0.ai/integrations/codex>
