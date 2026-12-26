# 公开基线调研第三路：MemOS、MemSkill、SAG-Mem

检索日期：2026-12-27。GitHub 星数、release 与 commit 均用 `curl -L -m 15` 核验；未使用已 403 的 `api.github.com`。“未查到”仅限本次检索的 arXiv 摘要/HTML/PDF、GitHub 仓库首页与 atom 源，不等同于证明代码仓库内没有测试。

## 汇总小表

| 工作 | 定位一句 | 公开基准/关键数字 | 仓库/星数 | 回滚、校验、恢复实测 | 来源 URL |
|---|---|---|---|---|---|
| MemOS | 把参数、激活、明文记忆统一成可治理、可迁移的“记忆操作系统”。 | arXiv v1 可提取正文未查到 LoCoMo/LongMemEval 分值或 KV-cache 评测值；当前官方 README 列 LoCoMo 88.83、LongMemEval 89.20，仓库标题称 35.24% token savings，README 另称云插件 token 用量降低 72%。 | `MemTensor/MemOS`：12,712 stars；最新 atom 条目为 `memos-local-plugin-v2.0.22`（2026-12-19），主版本线可见 `v2.0.36`（2026-11-09），最新提交 2026-12-19。 | 论文有版本回滚、冻结和 `Memory Rollback` 接口描述；未查到回滚成功率、耗时、一致性恢复等公开实测。 | [arXiv](https://arxiv.org/abs/2505.22101)；[PDF](https://arxiv.org/pdf/2505.22101)；[仓库](https://github.com/MemTensor/MemOS)；[releases](https://github.com/MemTensor/MemOS/releases.atom)；[commits](https://github.com/MemTensor/MemOS/commits/main.atom) |
| MemSkill | 把记忆提取、整合、剪枝做成可学习、可演化的“记忆技能”，由 controller 选技能、designer 改技能。 | LLaMA3.3-70B 主结果：LoCoMo F1 44.21/L-J 53.82，LongMemEval F1 31.12/L-J 60.89，ALFWorld 平均成功率 80.36；Qwen3-Next-80B 对应为 42.08/54.14、25.29/60.40、81.29。 | `ViktorAxelsen/MemSkill`：631 stars；arXiv 摘要与代码链接均指向该仓库。 | 有“最佳技能库快照＋奖励退化时回滚”的算法和训练稳定性说明；未查到独立的记忆回滚/恢复耗时或一致性实测。 | [arXiv](https://arxiv.org/abs/2602.02474)；[HTML 全文](https://arxiv.org/html/2602.02474v3)；[仓库](https://github.com/ViktorAxelsen/MemSkill) |
| SAG-Mem | 不做 LLM 抽取式摘要，保留完整对话分片，用 BM25、证据评估和查询时词法扩展找回互补证据。 | LoCoMo 83.08、LongMemEval 80.20；LongMemEval 比最强比较基线高 7.20 分；Lite 版分别为 77.09、77.20。摘要只称 overall scores，未注明具体指标名。 | 官方复现仓库 `Zleap-AI/SAG-Mem-Benchmark`：5 stars；论文另链 `TencentCloud/TencentDB-Agent-Memory`：31,693 stars，后者是更广义的团队级记忆中枢。 | arXiv 全文未查到 rollback、recovery、checkpoint、restore、validation 等机制或实测；基准仓库首页也未查到回滚/恢复测试。 | [arXiv](https://arxiv.org/abs/2611.33124)；[HTML 全文](https://arxiv.org/html/2611.33124v1)；[复现仓库](https://github.com/Zleap-AI/SAG-Mem-Benchmark)；[关联仓库](https://github.com/TencentCloud/TencentDB-Agent-Memory) |

## 1. MemOS（arXiv:2505.22101）

**是什么。** 论文把记忆提升为一等操作资源，用 MemCube 统一表示参数记忆、激活记忆和明文记忆，并提供生命周期管理、检索、调度与迁移等机制。[arXiv 摘要](https://arxiv.org/abs/2505.22101)

**论文内数字。** 本次在 [arXiv HTML v1](https://arxiv.org/html/2505.22101v1) 与 [PDF 可提取文本](https://arxiv.org/pdf/2505.22101) 中检索 `LoCoMo`、`LongMemEval`、`accuracy`、`F1`、`token` 均未命中；`KV-cache` 出现于机制描述，没有给出 KV-cache 压缩率、命中率或延迟数值。该版本标题为 “Short Version”，因此不排除图片型表格或后续版本另有评测，但本次未取得可引用数值。

**当前官方仓库数字。** [MemTensor/MemOS](https://github.com/MemTensor/MemOS) 首页 README 列有 OmniMemEval 口径分数：LoCoMo **88.83**、LongMemEval **89.20**、PersonaMem v2 **40.58**、HaluMem **80.91** 等；README 称这些结果通过 [OmniMemEval](https://github.com/MemTensor/OmniMemEval) 评测。仓库标题另写 **35.24% token savings**；2026-03-08 动态又称 MemOS Cloud OpenClaw 插件可降低 **72% token usage**，并把五个 agent 任务的平均完成率从 **36.63%** 提至 **50.87%**。这些是当前 README/产品口径，不能与 arXiv v1 的原始实验表混写。[仓库首页](https://github.com/MemTensor/MemOS)

**仓库动态。** 2026-12-27 抓取时星数为 **12,712**。[releases.atom](https://github.com/MemTensor/MemOS/releases.atom) 最新条目是 `MemOS Local Plugin v2.0.22`（2026-12-19）；按版本号可见的主 release 为 `v2.0.36`（2026-11-09）。[commits.atom](https://github.com/MemTensor/MemOS/commits/main.atom) 最新提交为 `6c63b6e`，时间 2026-12-19T04:09:09Z。

**回滚/校验/恢复。** 论文机制部分写有“memory lifecycle as a state machine and supports version rollback and freezing mechanisms to ensure auditability and temporal consistency”，系统图还列出 `Memory Rollback（Pip）`。[PDF 第 3 节附近](https://arxiv.org/pdf/2505.22101) 但本次未查到回滚成功率、恢复耗时、快照一致性、写入校验失败率等公开实测；GitHub 首页可提取 README 也未出现 `rollback`、`recovery`、`checkpoint`、`validation` 等对应测试说明。[仓库首页](https://github.com/MemTensor/MemOS)

## 2. MemSkill（arXiv:2602.02474）

**是什么。** MemSkill 把传统固定的记忆提取、整合、剪枝流程改造成可选择、可演化的技能集合：controller 选择少量技能，LLM executor 生成记忆，designer 从失败案例中修订或新增技能。[arXiv 摘要](https://arxiv.org/abs/2602.02474)

**公开结果。** [HTML v3 主结果表](https://arxiv.org/html/2602.02474v3) 中，LLaMA3.3-70B-Instruct 行的 MemSkill 为：LoCoMo **F1 44.21 / L-J 53.82**，LongMemEval **F1 31.12 / L-J 60.89**；ALFWorld 的 ALF-Seen、ALF-Unseen 成功率分别为 **77.14%**、**83.58%**，平均 **80.36%**。Qwen3-Next-80B-A3B 行对应为 LoCoMo **42.08/54.14**、LongMemEval **25.29/60.40**、ALFWorld 平均 **81.29%**。表注说明 LoCoMo 带 `▲` 的是迁移评测，ALFWorld 带 `†` 的使用上下文示例；论文还在摘要中报告 HotpotQA、ALFWorld 上的泛化提升，但本次未从主结果表提取到 HotpotQA 单值。

**代码仓库。** arXiv 摘要和评论均给出 [ViktorAxelsen/MemSkill](https://github.com/ViktorAxelsen/MemSkill)；`curl` 核验返回 HTTP 200，仓库标题为 “[NeurIPS'26] MemSkill: Learning and Evolving Memory Skills...”，2026-12-27 星数 **631**。

**回滚/校验/恢复。** MemSkill 不是完全没有回滚：附录 A.4 与 B.2 说明每轮演化后保存最佳技能库快照；若当前周期最后四分之一训练步的平均奖励低于历史最佳，就回滚到最佳快照并从该点继续；连续多轮无改善则早停并返回最佳快照。[HTML 全文 A.4/B.2](https://arxiv.org/html/2602.02474v3) 但这是**训练奖励驱动的技能库版本回滚**。本次未查到独立的回滚成功率、恢复耗时、记忆数据一致性校验、损坏恢复或真实会话故障注入实测；`recovery`、`restore` 未在论文全文命中，`checkpoint` 仅出现在可复现性说明中。仓库首页未出现 `rollback` 关键词；首页虽有 `recovery`、`checkpoint`、`validation` 等通用词，但未显示与记忆回滚直接对应的实验数据。[仓库首页](https://github.com/ViktorAxelsen/MemSkill)

## 3. SAG-Mem（arXiv:2611.33124）

**是什么。** SAG-Mem 保留不重叠的完整对话消息，构建时不调用 LLM 做摘要或关系抽取；查询时先 BM25 初检，再由证据评估器选择有用分片，并从选中证据提取词法线索进行第二轮检索，同时标注相对时间表达。[arXiv 摘要](https://arxiv.org/abs/2611.33124)

**公开结果。** 摘要给出 SAG-Mem 在 LoCoMo、LongMemEval 的 overall scores 分别为 **83.08**、**80.20**，并称 LongMemEval 比最强比较基线高 **7.20 分**；SAG-Mem-Lite 分别为 **77.09**、**77.20**。摘要未说明这两个 overall score 是 F1、LLM-judge 还是其他指标，引用时应保留原措辞“overall scores”。[arXiv 摘要](https://arxiv.org/abs/2611.33124)

**代码仓库。** 论文 HTML 链接两个仓库。[Zleap-AI/SAG-Mem-Benchmark](https://github.com/Zleap-AI/SAG-Mem-Benchmark) 标题自述为 “Official benchmark reproduction code for the SAG-Mem paper”，2026-12-27 星数 **5**。另一个 [TencentCloud/TencentDB-Agent-Memory](https://github.com/TencentCloud/TencentDB-Agent-Memory) 星数 **31,693**，但其定位是团队级 AI Agent 记忆中枢，覆盖 Chat Memory、Skill、LLM-Wiki、Code-Graph 等资产；不能直接等同于 SAG-Mem 论文的专用复现仓库。

**回滚/校验/恢复。** 本次在 [SAG-Mem HTML 全文](https://arxiv.org/html/2611.33124v1) 检索 `rollback`、`recovery`、`checkpoint`、`restore`、`validation`、`verification` 均未命中；[SAG-Mem-Benchmark 首页](https://github.com/Zleap-AI/SAG-Mem-Benchmark) 也未命中 `rollback`、`recovery`、`checkpoint`、`restore`，仅出现 `verification`。因此未查到记忆写入校验、快照回滚、故障恢复或一致性审计的公开实测。关联的 TencentDB 仓库首页有 `restore`、`validation` 等通用词，但本次未读到可归属于 SAG-Mem 实验的回滚指标。[TencentDB 仓库](https://github.com/TencentCloud/TencentDB-Agent-Memory)

## 4. 对论文写作的可引用边界

- 可写成：三者公开材料主要证明**检索/问答/任务表现**；MemOS 与 MemSkill 分别描述了记忆版本回滚或技能快照回滚机制，SAG-Mem 未给同类机制。
- 不宜写成：三者都已验证“记忆可回滚、可校验、可恢复”。本次未找到专门的回滚成功率、恢复时间、数据一致性或故障注入实验；MemSkill 的回滚证据是训练稳定性设计与定性说明，MemOS 的证据是架构描述。
- 仓库星数和版本会随时间变化；若终稿引用，建议在正式排版前再跑一次上述 atom 与仓库页面，并把“检索日期”保留在补件或脚注中。
