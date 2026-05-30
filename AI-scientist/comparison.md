# AutoResearchClaw、SAGA、AutoSOTA 的 Planner 设计模式对比

核验日期：2026-05-28  
范围说明：这里的 Planner 按“系统如何把高层科研意图转化为后续可执行、可验证、可迭代的计划对象”来理解。三者命名并不完全一致：SAGA 有显式 `Planner` 模块；AutoResearchClaw 更像由 Stage 1-8 串联形成的研究规划链；AutoSOTA 的规划职责分散在 `AgentObjective`、`AgentIdeator`、`AgentScheduler` 和 `AgentSupervisor` 中。

## 1. 总体结论

三者都不是传统意义上只输出 action list 的 Planner。它们的核心差异在于“规划对象”不同：

- **AutoResearchClaw** 规划的是“从 topic 到可证伪研究假设”的证据链。它的设计模式是 **文献驱动的阶段式假设规划器**：先把研究 topic 规范化，再拆问题、检索真实文献、抽取知识卡、综合 gap，最后生成可测假设。
- **SAGA** 规划的是“优化目标本身”。它的设计模式是 **目标自演化规划器**：Planner 每轮根据 Analyzer 报告修改 objective set，让系统不再被固定、残缺、可被钻空子的代理目标锁死。
- **AutoSOTA** 规划的是“在已有论文代码仓库中如何合法提升指标”。它的设计模式是 **受约束的优化假设库 + 调度器**：先复现 baseline、理解代码和评估协议，再生成可实现、可评估、不过红线的 idea，并通过 Scheduler 逐轮执行、回滚、记录和再构思。

一句话对比：

| 系统 | Planner 的核心问题 | Planner 产物 | 最重要的约束 |
| --- | --- | --- | --- |
| AutoResearchClaw | “这个研究 topic 能推出哪些有依据、可证伪的研究假设？” | `goal.md`、`problem_tree.md`、`search_plan.yaml`、`synthesis.md`、`hypotheses.md` | 真实文献、引用可追踪、阶段 gate、HITL |
| SAGA | “当前 objective 是否仍然代表真实科学目标？下一轮该如何改目标？” | objective specifications：名称、描述、类型、方向、权重、reasoning | objective 必须可计算、可实现、可优化 |
| AutoSOTA | “在不破坏评估协议的前提下，哪些代码改动最可能提升主指标？” | `idea_library.md`、执行队列、score ledger、best commit | red-line system、baseline 可复现、代码可落地、指标一致性 |

## 2. AutoResearchClaw：阶段式证据规划器

### 2.1 规划对象

AutoResearchClaw 的 Planner 不表现为一个单独的 `Planner` 类，而是表现为前 8 个阶段组成的规划链：

```text
Topic
  -> TOPIC_INIT
  -> PROBLEM_DECOMPOSE
  -> SEARCH_STRATEGY
  -> LITERATURE_COLLECT
  -> LITERATURE_SCREEN
  -> KNOWLEDGE_EXTRACT
  -> SYNTHESIS
  -> HYPOTHESIS_GEN
  -> hypotheses.md
```

它的规划对象不是实验 action，也不是优化 objective，而是“研究问题的证据化展开”。系统先把用户的一句话 topic 变成 SMART research goal，再把 goal 分解为子问题和风险，然后用真实学术 API 收集文献，抽取 evidence cards，综合出 clusters、gaps、opportunities，最后才生成 hypotheses。

这是一种 **evidence-first planning**：先构造证据空间，再构造假设空间。它避免了常见的“LLM 直接 brainstorm research idea”模式。

### 2.2 输入、状态与输出

输入主要是：

- 用户给出的自然语言 topic；
- 配置中的研究领域、质量阈值、硬件环境、LLM 设置；
- 每一阶段前序 artifact，例如 `goal.md`、`problem_tree.md`、`shortlist.jsonl`、`cards/*.md`；
- 可选的人类指导，尤其是 Stage 7-8 的 Idea Workshop。

状态管理主要靠文件 artifact，而不是靠长上下文记忆。每个阶段都有明确输入输出，失败时可以定位到某个 stage。其结果是系统具备可恢复性、可审计性和比较好的可解释性。

关键输出包括：

- `goal.md`：规范化研究目标；
- `problem_tree.md`：研究问题分解；
- `search_plan.yaml` / `queries.json`：检索策略；
- `candidates.jsonl` / `references.bib`：真实文献候选；
- `shortlist.jsonl`：筛选后的文献；
- `cards/*.md`：结构化知识卡片；
- `synthesis.md`：聚类、gap、机会点；
- `hypotheses.md`：最终可证伪假设；
- `novelty_report.json`：可选的新颖性检查。

### 2.3 设计模式

**模式名：Artifact-Gated Evidence Funnel**

这个模式的核心是把开放的科研构思压成一个逐层收窄的 artifact funnel：

```text
模糊 topic
  -> 规范目标
  -> 问题树
  -> 检索策略
  -> 文献池
  -> 精筛文献
  -> 证据卡片
  -> gap synthesis
  -> hypotheses
```

它有三个关键特征：

- **阶段化收敛**：每一阶段都减少不确定性，把下一阶段的输入变得更具体。
- **证据中介层**：不是从文献直接跳到假设，而是先提取 knowledge cards，再综合 gap。
- **质量门控**：文献筛选、实验设计、质量 gate 可以人工审批或自动通过；拒绝时可回滚到指定阶段。

### 2.4 Planner 的强项

AutoResearchClaw 的强项在于“研究假设的来源可追踪”。如果目标是从一个粗糙 topic 产出论文级研究方案，它比单轮 brainstorm 更稳，因为它强制假设来自文献 gap 和证据卡片。

它还适合人类共创。Co-Pilot 模式允许人类在 Stage 7-8 的 Idea Workshop 参与假设共创，在 Stage 9 审核实验设计，在后续写作阶段协同修改。也就是说，Planner 不是完全自动化黑箱，而是可以在高杠杆节点停下来吸收专家判断。

### 2.5 Planner 的弱点

它的核心循环较偏“研究流程自动化”，不如 SAGA 那样把 objective evolution 作为主要能力，也不如 AutoSOTA 那样把每个 idea 绑定到代码改动、git 快照和真实指标反馈。AutoResearchClaw 后续有 Stage 15 的 PROCEED / REFINE / PIVOT 决策，但前 8 阶段的 Planner 本质上仍是一个较强的阶段式 funnel，而不是一个持续重写 reward landscape 的外环控制器。

它还依赖文献检索质量。如果检索 query 偏了、文献筛选漏掉关键工作，后续假设会系统性偏移。

## 3. SAGA：目标自演化 Planner

### 3.1 规划对象

SAGA 的 Planner 最纯粹。它规划的不是“先做什么动作”，而是“下一轮应该优化什么目标”。论文把 SAGA 定义为 bi-level architecture：外环由 LLM agents 分析优化结果、提出新 objectives、转成可计算 scoring functions；内环在当前 objectives 下搜索候选方案。

SAGA 的 Planner 输入包括：

- high-level scientific goal；
- context information；
- initial objectives；
- previous Analyzer report；
- Implementer 的实现失败反馈。

Planner 输出的是 objective specifications，而不是自然语言建议。一个 objective 通常包含：

- objective name；
- description；
- objective type，例如 candidate-wise、population-wise、filter；
- optimization direction，例如 maximize / minimize；
- optional weight；
- reasoning；
- 实现提示或计算方式说明。

### 3.2 设计模式

**模式名：Objective-Evolving Outer Loop**

SAGA 的核心模式是：

```text
High-level goal + context
  -> Planner proposes objectives
  -> Implementer converts objectives into scoring functions
  -> Optimizer searches candidates under current objectives
  -> Analyzer diagnoses candidate population and objective conflicts
  -> Planner revises objectives
  -> next iteration
```

Planner 在后续轮次中可以执行多种 objective 操作：

- retain：保留有效目标；
- modify：修改目标描述、阈值或计算方式；
- remove：删除误导优化的目标；
- add：新增缺失目标；
- reweight：调整目标权重；
- add filter：加入硬约束；
- compose：构造 composite objective 来表达 trade-off。

这个模式的关键不是“多加几个指标”，而是根据 Analyzer 给出的 population-level evidence 动态重塑 reward landscape。

### 3.3 与 Implementer 的闭环

SAGA 的 Planner 被可计算性强约束。它提的 objective 必须交给 Implementer 实现为 scoring function。Implementer 会尝试匹配已有 scorer；如果没有，就调研方法、写 Python 代码并在隔离环境中测试。

如果某个 objective 不可计算或不可靠，Implementer 会把失败原因返回给 Planner。Planner 需要重新提出更可实现的目标。这是 SAGA 最重要的工程约束之一：Planner 不能只“说科学上重要”，还要让目标能进入批量评分管线。

### 3.4 与 Analyzer 的闭环

Analyzer 是 Planner 的证据来源。它会分析每个 objective 的均值、方差、极值、趋势、收敛情况、目标冲突，并用领域工具调查候选结构或性质。Planner 据此决定下一轮 objective set。

所以 SAGA 的 Planner 智能来自两部分：

- LLM 的领域推理和目标设计能力；
- Analyzer 从上一轮候选群体中提取的真实失败模式。

这使它比固定目标优化器更不容易被 imperfect proxy 带偏。

### 3.5 Planner 的强项

SAGA 最强的是处理“科学目标不能一次性写成完美 objective”的场景。很多科学设计问题都有代理指标失真：分子活性高但不可合成，材料性质好但稀土风险高，蛋白打分高但结构不可信。SAGA 的 Planner 允许系统发现这些失败模式后，把它们变成新的 objective 或 filter。

这是一种很适合科学发现的设计：不是只优化候选，而是优化“评价候选的方式”。

### 3.6 Planner 的弱点

SAGA 对可计算 objective 依赖很强。若某个关键科学属性没有可靠计算代理，Planner 可能只能提出弱替代指标，或者需要人工/实验反馈补足。

另外，SAGA 的 Planner 不负责端到端论文复现、仓库修复、代码优化或论文写作。它更像一个通用 objective-design engine，需要与具体 Optimizer、Implementer、实验平台配合。

## 4. AutoSOTA：受约束的优化假设 Planner

### 4.1 规划对象

AutoSOTA 面向的是一个更工程化的问题：给定一篇 AI 论文及其代码仓库，如何在可复现实验和严格评估协议下自动发现更强版本。

它的 Planner 职责分散在多个 agent 中：

- `AgentObjective`：把论文结果转成目标指标和评估 rubric；
- `AgentIdeator`：生成受约束的优化假设库；
- `AgentScheduler`：调度 idea 的执行、实验、记录、回滚和 best 版本维护；
- `AgentSupervisor`：用 red-line system 约束所有 idea 和代码改动。

因此 AutoSOTA 的 Planner 不是一个单点模块，而是一个 **hypothesis planning + execution scheduling + validity supervision** 的组合体。

### 4.2 规划前置条件

AutoSOTA 不会一上来就生成 idea。它通常先完成：

```text
论文 / 目标说明
  -> 找到并准备代码仓库
  -> 初始化环境
  -> 发现训练/评估命令
  -> 跑出实际 baseline
  -> 生成 code_analysis.md
  -> 生成 research_report.md
  -> 构建 idea_library.md
```

这点和 AutoResearchClaw、SAGA 都不同。AutoSOTA 的 idea 必须落在一个真实仓库和真实评估命令上。它不是问“科研上应该探索什么”，而是问“在这个 repo、这个 metric、这个 evaluation boundary 内，哪些改动值得试”。

### 4.3 设计模式

**模式名：Protocol-Preserving Hypothesis Library**

AutoSOTA 的规划模式是：

```text
target.md + paper.pdf + runnable repo + baseline
  -> code_analysis.md
  -> research_report.md
  -> idea_library.md
  -> red-line audit
  -> choose idea
  -> git snapshot
  -> code modification
  -> run evaluation
  -> record score
  -> update idea library
  -> select next idea / trigger leap path
```

它的核心不是生成很多 idea，而是把每个 idea 同时对齐到四个维度：

- **Metric Alignment**：必须直接服务主指标；
- **Implementation Alignment**：必须能落到当前代码文件、函数、配置或训练流程；
- **Constraint Alignment**：不能破坏评估协议、数据划分、metric 计算、任务定义；
- **Optimization Lever Alignment**：必须对应可操作杠杆，例如 loss、模型结构、训练 schedule、推理策略、模块替换等。

### 4.4 Red-line system

AutoSOTA 的 Planner 设计里，最有特色的是 AgentSupervisor 的红线系统。它把“什么算合法提升”定义成硬边界，防止系统通过作弊式路径得到指标提升。

典型红线包括：

- 不能修改评估指标参数；
- 不能修改评估脚本、聚合逻辑或 metric 计算；
- 不能伪造、覆盖、硬编码模型输出；
- 不能为了主指标严重牺牲其他关键指标；
- 不能破坏 train/test split；
- 不能修改、过滤、重采样数据；
- 必须识别并遵守论文特有约束。

这些红线不是最后检查一次，而是贯穿多个层次：`code_analysis.md` 中要列 hard constraints；生成 `idea_library.md` 后要做 audit；动态生成 Leap idea 时再检查；主 prompt 中也把红线作为最高优先级规则。

### 4.5 Scheduler 与 Leap Path

AutoSOTA 的 Planner 不只是静态 idea library。Scheduler 会根据历史结果、失败日志、score ledger 和当前 best commit 决定下一步。

常规循环是：

```text
反思历史结果
  -> 选择 idea
  -> git 快照
  -> 修改代码
  -> 运行评估
  -> debug 或回滚
  -> 记录 scores.jsonl
  -> 更新 idea_library.md
```

如果系统长期停留在低维参数调整，AutoSOTA 会触发 Leap Path，强制产生结构性或算法性 idea。对高风险结构性改动，它还引入 honeymoon period：初次结果不好时不立刻放弃，而是允许几轮修补，避免过早淘汰潜在高收益方向。

### 4.6 Planner 的强项

AutoSOTA 的强项是工程落地和协议完整性。它不会只生成“可听起来合理”的 idea，而是要求 idea 能落在代码仓库中，被真实评估命令验证，并且全程可回滚、可记录、可复现。

这让它特别适合 AI 模型优化、论文复现和经验性 SOTA 改进场景。

### 4.7 Planner 的弱点

它的适用条件很窄：需要已有论文、已有代码、可跑环境、明确 metric、可控实验成本。它更像“自动化科研工程师”，而不是开放式科学假说发现系统。

AutoSOTA 的创新空间也受仓库、评估协议和成本限制。红线系统保证合法性，但也会排除一些需要改变任务定义或实验协议才能体现价值的研究方向。

## 5. 横向对比矩阵

| 维度 | AutoResearchClaw | SAGA | AutoSOTA |
| --- | --- | --- | --- |
| Planner 形态 | 23-stage pipeline 中的前 8 阶段构成研究规划链 | 显式 Planner 模块 | AgentObjective + AgentIdeator + AgentScheduler + AgentSupervisor |
| 核心规划对象 | 研究假设 | objective set | 代码优化 idea 与执行顺序 |
| 起点 | 用户 topic | 高层科学设计目标 | 论文、代码仓库、baseline、target metric |
| 中间状态 | 阶段 artifact | objective specs、scoring functions、analysis reports | code_analysis、research_report、idea_library、scores.jsonl、git tags |
| 输出粒度 | hypothesis-level | objective-level | implementation-level |
| 主要反馈 | 文献筛选、HITL、后续实验决策 | Analyzer 报告、Implementer 可实现性反馈 | 实验分数、debug 结果、red-line audit、git history |
| 核心闭环 | 文献 -> 综合 -> 假设；后续可 PIVOT 回假设 | Planner -> Implementer -> Optimizer -> Analyzer -> Planner | Idea -> Code change -> Eval -> Record -> Reflect -> Next idea |
| 可验证性来源 | 文献证据、引用、新颖性检查 | scoring function 可计算性和候选群体表现 | 真实评估命令、分数账本、版本控制 |
| 防幻觉机制 | 真实文献 API、citation verification、claim verification | objective 必须可实现，Analyzer 用数据诊断 | red-line system、评估脚本边界、score ledger |
| 人类参与 | gate-only、checkpoint、co-pilot、step-by-step 等 | co-pilot、semi-pilot、autopilot | 支持用户 priors、steer、轮间暂停；核心是监督式自动优化 |
| 最适合场景 | 从 topic 自动形成论文级研究假设和写作流程 | 科学设计中 objective 不完备、需要动态演化 | 有代码和指标的 ML 论文复现与 SOTA 优化 |
| 主要风险 | 检索覆盖不足会导致假设偏；阶段链较长 | 关键科学属性无法计算时受限 | 依赖可运行仓库和可控成本；创新受评估边界限制 |

## 6. 三种 Planner 模式的本质差异

### 6.1 AutoResearchClaw 是“证据组织器”

它的核心价值是把研究构思和真实文献连接起来。Planner 的任务是逐步减少“研究问题是什么、已有工作是什么、gap 在哪里、假设是否可证伪”的不确定性。

它适合回答：

> 我有一个研究方向，怎样把它变成有文献依据、可写论文、可设计实验的假设？

### 6.2 SAGA 是“目标设计器”

它的核心价值是承认初始 objective 往往不完美，并让系统自动发现 objective 缺陷。Planner 的任务是持续修正评价标准，让 optimizer 不再只追逐错误代理指标。

它适合回答：

> 当前优化出来的候选为什么“分高但没用”？下一轮应该加什么目标、删什么目标、改什么权重？

### 6.3 AutoSOTA 是“合法优化调度器”

它的核心价值是把开放式 idea 生成变成有边界的工程优化。Planner 的任务是生成能改代码、能跑实验、不过红线、能被分数验证的候选方案，并决定执行顺序。

它适合回答：

> 在不改评估协议的前提下，怎样自动把这个论文仓库优化到更高指标？

## 7. 可复用的 Planner 设计模式

从这三个系统可以抽象出几类通用模式。

### 7.1 先把模糊目标变成稳定 artifact

三者都不直接让 LLM 面对模糊请求裸奔：

- AutoResearchClaw 先生成 `goal.md` 和 `problem_tree.md`；
- SAGA 把 high-level goal 固定为贯穿所有迭代的 scientific charter；
- AutoSOTA 要求 `target.md` 明确主指标、baseline、方向和不可改协议。

可复用原则：Planner 的第一职责不是“规划动作”，而是把任务边界写成稳定、可引用、可审查的 artifact。

### 7.2 规划输出必须类型化

三者都避免只输出自由文本：

- AutoResearchClaw 用阶段 artifact 串联；
- SAGA 用 objective specs；
- AutoSOTA 用 idea library、audit table、score ledger、git tags。

可复用原则：Planner 输出越结构化，后续 agent 越能执行、验证和回滚。

### 7.3 让 Planner 被反馈约束

三者的 Planner 都不是一次性规划：

- AutoResearchClaw 有 gate、HITL、Stage 15 的 REFINE / PIVOT；
- SAGA 每轮由 Analyzer 和 Implementer 反馈驱动目标重写；
- AutoSOTA 每轮用实验结果、debug 状态和分数账本更新 idea library。

可复用原则：长期科研 agent 的 Planner 必须有反馈入口，否则会变成静态 prompt generator。

### 7.4 把“不可做的事”显式写进 Planner

AutoSOTA 最强，SAGA 次之，AutoResearchClaw 也有类似思想：

- AutoSOTA 有 red-line system；
- SAGA 要求 objective 可计算、可实现；
- AutoResearchClaw 强调真实文献、citation verification、反幻觉。

可复用原则：Planner 不只需要知道目标，也需要知道边界。没有边界的自动科研系统很容易通过改变问题定义来获得虚假进展。

### 7.5 用外部记忆替代长上下文幻想

三者都大量使用外部状态：

- AutoResearchClaw：`artifacts/<run_id>/stage-XX/*`；
- SAGA：objectives、analysis reports、scoring functions、candidate history；
- AutoSOTA：`memory/`、`results/scores.jsonl`、git commits、`_best` tag。

可复用原则：Planner 的记忆应该落盘，不能只放在 LLM 上下文里。

## 8. 适用场景建议

如果目标是“从一个 research topic 自动生成论文级研究方案”，优先借鉴 AutoResearchClaw。它的 staged evidence funnel 可以保证假设有文献来源、gap 来源和 artifact 轨迹。

如果目标是“在科学设计任务里动态发现更好的评价指标”，优先借鉴 SAGA。它的 objective-evolving outer loop 很适合药物、材料、蛋白、DNA、流程设计等代理目标容易失真的问题。

如果目标是“自动优化已有 ML 论文代码仓库并提升指标”，优先借鉴 AutoSOTA。它对 repo、metric、baseline、red line、git rollback、score ledger 的工程化设计最完整。

如果要做一个综合型 AI Scientist，可以考虑组合三者：

```text
AutoResearchClaw-style scoping
  -> 文献证据和研究假设
  -> SAGA-style objective evolution
  -> 动态修正实验评价标准
  -> AutoSOTA-style code optimization
  -> 合法改代码、跑实验、记录 best version
```

## 9. 设计取舍总结

| 取舍 | AutoResearchClaw | SAGA | AutoSOTA |
| --- | --- | --- | --- |
| 创造性来源 | 文献 gap + 多角色假设生成 | 目标空间演化 | 代码杠杆 + SOTA prior + 实验反馈 |
| 工程约束强度 | 中等，偏研究流程和引用完整性 | 中等，偏 scoring function 可实现性 | 很强，偏 repo、metric、red line、git |
| 科学有效性保障 | 真实文献和引用验证 | objective 可计算 + Analyzer 诊断 | 协议一致性 + 真实评估 |
| 自动化深度 | 从 topic 到论文交付链 | 从目标到候选优化外环 | 从论文仓库到改进代码仓库 |
| 泛化能力 | 对研究主题较泛化 | 对科学设计任务较泛化 | 对 ML 代码优化场景最强 |
| 最大短板 | 假设执行反馈较晚 | 依赖计算代理目标 | 依赖可运行仓库和明确指标 |

## 10. 最终判断

三者代表了三种不同的 Planner 进化方向：

1. **AutoResearchClaw** 把 Planner 做成“研究流程的证据漏斗”。它解决的是开放 research topic 容易漂移、容易幻造引用、难以形成可证伪假设的问题。
2. **SAGA** 把 Planner 做成“评价函数的进化器”。它解决的是固定 objective 不足以代表真实科学目标、优化器会钻代理指标空子的问题。
3. **AutoSOTA** 把 Planner 做成“受协议约束的工程优化调度器”。它解决的是已有论文代码难复现、优化 idea 难落地、指标提升容易不合法的问题。

从 Planner 设计模式角度看，三者的共同趋势很清楚：先进的科研 Planner 不再输出简单步骤列表，而是输出可审计 artifact、可计算目标、可执行假设和可验证状态迁移。真正的差异在于系统把“科学规划”绑定在哪个对象上：文献证据、优化目标，还是代码实验。

## 参考来源

- AutoResearchClaw README：<https://github.com/aiming-lab/AutoResearchClaw/blob/main/README.md>
- AutoResearchClaw stage 定义：<https://raw.githubusercontent.com/aiming-lab/AutoResearchClaw/main/researchclaw/pipeline/stages.py>
- AutoResearchClaw 默认 prompts：<https://raw.githubusercontent.com/aiming-lab/AutoResearchClaw/main/prompts.default.yaml>
- AutoResearchClaw synthesis / hypothesis 实现：<https://raw.githubusercontent.com/aiming-lab/AutoResearchClaw/main/researchclaw/pipeline/stage_impls/_synthesis.py>
- SAGA arXiv HTML：<https://arxiv.org/html/2512.21782v2>
- SAGA Planner 代码：<https://raw.githubusercontent.com/btyu/SAGA/refs/heads/main/modules/shared/planner/general_planner.py>
- AutoSOTA arXiv：<https://arxiv.org/abs/2604.05550>
- AutoSOTA PDF：<https://tsinghua-fib-lab.github.io/AutoSOTA/AutoSOTA.pdf>
- AutoSOTA CLI Guide：<https://github.com/tsinghua-fib-lab/AutoSOTA/blob/main/cli_guide.md>
- AutoSOTA STaRFormer master prompt 示例：<https://github.com/tsinghua-fib-lab/AutoSOTA/blob/main/paper-83-STaRFormer/optimization_runs/logs/master_prompt.md>
- 本地材料：`AutoResearchClaw/Planner.md`、`SAGA/Planner.md`、`AutoSOTA/Planner.md`、`AutoSOTA/Pipeline.md`
