可以把 AutoSOTA 的 **Idea 生成**理解成一个“**受约束的科研假设构造器**”，而不是普通的 LLM 头脑风暴。它的核心目标是：在真正花 GPU 运行实验之前，先生成一批**可实现、可评估、不会作弊、且有潜在提升空间**的优化假设。

下面我按真实流程细拆。

---

## 1. Idea 生成发生在什么时候？

它不是一上来就生成 idea，而是在前面几个条件满足之后才开始：

```text
论文/目标说明
  ↓
代码仓库已能运行
  ↓
baseline 已经实测出来
  ↓
代码结构、评估命令、关键模块、硬约束已分析
  ↓
文献调研报告可选生成
  ↓
进入 Idea Library 构建
```

论文中的 Scheduler 把优化流程分成 Phase 0 到 Phase 3：Phase 0 先测 baseline，Phase 1 做代码与论文理解，Phase 2 构建初始 Idea Library，Phase 3 才是迭代优化循环。Phase 1 的输出是 `code_analysis.md`，里面包括仓库结构、评估脚本、算法分支、运行时间估计和不可修改的 hard constraints；Phase 2 的输出则是结构化的 `idea_library.md`。([arXiv][1])

CLI 文档里也能看到类似流程：Onboard 阶段自动发现 eval 命令和基线指标，Research 阶段调用 deep research 模型调研 SOTA 方案，然后 Claude 生成 idea library，之后进入 Optimize 循环。([GitHub][2])

---

## 2. Idea 生成用哪些上下文？

AutoSOTA 的 idea 不是只根据论文标题生成的，它至少吃下面几类信息。

### 2.1 优化目标：`target.md`

用户或系统需要写清楚：

```text
论文是什么
任务是什么
主指标是什么
baseline 是多少
优化方向是 higher-is-better 还是 lower-is-better
评测协议哪些东西不能改
```

CLI 文档中 `paper/target.md` 被明确作为优化目标文件，里面包含论文信息、任务、指标、基线值和优化方向。([GitHub][2])

这一步的意义是：**idea 必须围绕主指标生成**，不能泛泛地说“提升模型效果”。

---

### 2.2 论文 PDF：`paper.pdf`

论文 PDF 是可选的，但有助于模型理解方法背景、实验设定和论文的核心贡献。CLI 文档明确把 `paper/paper.pdf` 作为可选输入，作用是帮助 Claude 理解背景。([GitHub][2])

这类信息通常用于判断：

```text
原方法的核心模块是什么
哪些改动属于“增强原方法”
哪些改动会变成“换了一个方法”
论文实验设置有哪些隐含约束
```

---

### 2.3 代码理解：`code_analysis.md`

这是最关键的上下文之一。它不是普通代码摘要，而是一个“可改点地图”。

一个典型的 `code_analysis.md` 会包括：

```text
Pipeline Summary
Key Source Files
Evaluation Procedure
Optimization Levers
Hard Constraints / Red Lines
Initial Hypotheses
```

在公开的 STaRFormer 运行 prompt 中，Phase 1 明确要求 agent 记录 pipeline、关键源文件、评估命令、输出解析方式、运行时间、优化 levers，以及 hard constraints。([GitHub][3])

这一步让 idea 从“抽象建议”变成“能落到文件和函数上的修改”。例如，不只是说“改进 contrastive learning”，而是要能定位到：

```text
src/nn/loss.py
SemiSupervisedCL._forward_global_contrastive
configs/callbacks/model_ckpt/pam.yaml
configs/callbacks/early_stop/pam.yaml
```

---

### 2.4 已知优化杠杆：Known Optimization Levers

AutoSOTA 会从代码和配置里抽取可改参数、模块和训练流程。STaRFormer 的公开 prompt 中就列出了 loss、Transformer 超参、DAREM mask 参数、training hyperparameters、output head、optimizer、LR scheduler 等候选杠杆。([GitHub][3])

这类 levers 大致分成几类：

```text
损失函数：temperature、contrastive weight、label smoothing
模型结构：d_model、n_head、layer 数、pooling 方式
训练过程：learning rate、batch size、scheduler、early stopping
推理逻辑：ensemble、rerank、post-processing
算法模块：attention、prototype、memory、retrieval、TTA
```

这一步非常重要，因为它把 idea 生成从“理论空间”压缩到“这个仓库真的能改的空间”。

---

### 2.5 文献调研：`research_report.md`

AutoSOTA 不只读当前仓库，还会用外部 research 模型生成一个领域相关的 prior report。论文中说 AgentIdeator 会查询一个 research-capable model，生成和任务相关的先验报告，内容来自 SOTA 文献模式、经验启发和社区最佳实践。([arXiv][1])

CLI 文档也说明，Research 阶段可以使用专用 deep research 模型，例如 `openai/o4-mini-deep-research`、`openai/o3-deep-research`、`perplexity/sonar-deep-research`；普通 chat 模型也能填，但不会真正联网，只凭训练数据回答。([GitHub][2])

这一步的作用是生成“跨论文迁移”的 idea，比如：

```text
把 SupCon 引入当前 contrastive learning
把 Focal Loss 引入分类任务
把 Cosine Annealing 引入训练调度
把 prototype regularization 引入表示学习
把 attention pooling 替代 CLS pooling
```

---

### 2.6 用户先验：`paper/priors/`

CLI 支持用户额外注入先验知识：

```text
references.md   背景文献与已知技术
ideas.md        用户直接指定的 idea，必须纳入 idea library
directions.md   探索方向约束：PREFERRED / FORBIDDEN
```

这些文件放在 `paper/priors/` 或通过 `--priors-dir` 指定，Claude 在生成 idea 时会优先参考。([GitHub][2])

所以 AutoSOTA 的 idea 生成不是完全黑盒，用户可以显式规定：

```text
优先探索轻量结构改进
禁止换 backbone
禁止增加推理成本
必须尝试某个 loss
不要碰 prompt 模板
```

---

## 3. Idea 生成的核心不是“多想几个”，而是“四重对齐”

论文中 AgentIdeator 的关键定义是：它不是 unconstrained brainstorming，而是 protocol-respecting structured hypothesis construction，也就是“遵守实验协议的结构化假设构造”。它会生成一个 risk-aware hypothesis library，并记录每个候选 idea 为什么可接受、为什么被拒绝，或为什么需要人工复审。([arXiv][1])

它对每个候选 idea 做四个维度的对齐：

### 3.1 Metric Alignment：指标对齐

idea 必须直接服务于目标指标。

例如目标是 `test_f1`，好 idea 应该说：

```text
这个改动预计提升 test_f1，因为它减少类别边界混淆
```

而不是只说：

```text
这个改动可能让 loss 更低
```

如果 loss 下降但 F1 不升，这个 idea 对主目标就不够直接。

---

### 3.2 Implementation Alignment：实现对齐

idea 必须在当前代码库中可实现。

一个合格 idea 应该包含：

```text
要改哪个文件
要改哪个函数
改动大概多少行
是否需要新增模块
是否会破坏已有接口
能否用现有评估命令验证
```

论文明确说，proposal generator 需要同时具备代码库深度理解和 SOTA 研究知识；没有代码理解，proposal 无法实现；没有研究上下文，搜索就会退化成局部参数调节。([arXiv][1])

---

### 3.3 Constraint Alignment：约束对齐

idea 不能破坏实验可比性。

比如不能：

```text
改评估脚本
改测试集
把测试集混入训练
修改 metric 计算方式
硬编码输出
把 mean reporting 换成 best-of-N reporting
```

这些限制由 AgentSupervisor 的 red-line system 约束。论文列出红线包括：不能改评估指标参数、不能改评估脚本和聚合逻辑、不能伪造或硬编码输出、不能通过牺牲其他指标刷主指标、不能破坏 train/test split、不能修改数据集，并且每篇论文还要识别 paper-specific constraints。([arXiv][1])

---

### 3.4 Lever Alignment：杠杆对齐

idea 要能映射到具体“优化杠杆”。

例如：

```text
抽象 idea：
提升表示学习的类别区分度

落地 lever：
把当前 semi-supervised contrastive loss 改成 supervised contrastive loss

代码位置：
SemiSupervisedCL._forward_global_contrastive

预期指标：
test_f1 提升

风险：
batch 内同类样本少时，positive pair 不足
```

这就是把“科研想法”落地成“代码实验”的关键步骤。

---

## 4. Idea Library 的结构长什么样？

AutoSOTA 最终把 idea 写入 `idea_library.md`，它既是候选池，也是长期记忆。

公开的运行 prompt 中给出的 schema 大致是：

```markdown
### IDEA-001: <title>
- **Type**: PARAM / CODE / ALGO
- **Priority**: HIGH / MEDIUM / LOW
- **Risk**: LOW / MEDIUM / HIGH
- **Description**: What exactly to change, and how
- **Hypothesis**: Expected effect on target metric and other metrics
- **Status**: PENDING
- **Result**: fill in after execution
```

下面还会有一个 `Iteration Log` 表，记录每轮执行哪个 idea、前后分数、delta、状态和关键 takeaway。([GitHub][3])

论文层面说初始 library 至少包含 10 个 idea，并给每个 idea 标注类型、优先级、风险等级和实现假设；idea 按 micro、meso、macro 三个粒度组织。([arXiv][1])

---

## 5. Idea 类型：PARAM / CODE / ALGO / LEAP

AutoSOTA 不是把所有 idea 平等对待，而是分层。

### 5.1 PARAM：参数级 idea

这是最低层的 idea，例如：

```text
learning rate 从 1e-3 改到 5e-4
temperature 从 0.5 改到 0.2
batch size 从 256 改到 128
threshold 从 0.5 改到 0.3
dropout 从 0.1 改到 0.05
```

它们实现简单、风险低，但论文和公开 prompt 都强调，纯参数调节通常难以带来大突破。公开 prompt 甚至要求 PARAM ideas 最多 4 个，并且标成低优先级。([GitHub][3])

---

### 5.2 CODE：算法逻辑级 idea

这是“改代码逻辑，但不一定引入全新理论模块”的 idea，例如：

```text
把 greedy decoding 改成 beam search
把固定窗口聚合改成自适应窗口聚合
把 checkpoint monitor 从 val/loss 改成 val/f1
把 ReduceLROnPlateau 改成 cosine annealing
把简单平均 ensemble 改成加权 ensemble
```

这种 idea 通常改动几十行以内，但比单纯调参更有结构性。

---

### 5.3 ALGO：算法/结构级 idea

这是 AutoSOTA 更希望优先探索的类型，例如：

```text
引入 supervised contrastive loss
加入 prototype regularization
加入 attention pooling
加入 test-time augmentation
引入 cross-paper technique
重构 loss function
新增一个 pipeline stage
```

公开 prompt 要求 Tier 1 的 Architecture & Cross-paper Integration 至少生成 6 个，并且每个 Tier 1 idea 要明确说明来源论文或技术；Tier 2 的 Algorithmic Logic Rewrite 也至少生成 6 个。([GitHub][3])

---

### 5.4 LEAP：跳出局部最优的结构性 idea

LEAP 是一个特殊机制。若最近 3 轮都是 PARAM 类型，系统会强制进入 Leap Path，不再从现有 idea library 里挑，而是做一次专门的 “A + B” 跨域组合式构思。论文中也说，如果最近几轮都是参数级调整，当前迭代会被强制转入 Leap Path，要求生成一个新的结构性优化 idea。([arXiv][1])

公开 prompt 对 Leap Path 的描述更具体：

```text
A = 当前论文的核心方法、pipeline、framework
B = 来自另一篇论文或另一个领域的技术、模块、算法
目标 = 找到 A 的结构性瓶颈，再引入 B 修补这个瓶颈
```

例如：

```text
Transformer + 图结构 → Graph Transformer
ResNet + Squeeze-and-Excitation → SE-ResNet
U-Net + Attention Gates → Attention U-Net
```

Leap Path 要求 agent 先诊断 A 的瓶颈，再提出 3 个候选 B 模块，分别说明来源、如何集成、预期影响、复杂度和风险，然后选一个 expected gain × feasibility 最大且风险较低的候选执行。([GitHub][3])

---

## 6. 初始 Idea Library 怎么生成？

可以把它抽象成下面这个流程：

```text
输入：
  target.md
  paper.pdf
  code_analysis.md
  research_report.md
  user priors
  baseline metrics
  hard constraints

步骤：
  1. 解析目标指标和优化方向
  2. 读取代码分析，找出可改 levers
  3. 读取研究报告，提取可迁移技术
  4. 生成 Tier 1 ALGO ideas
  5. 生成 Tier 2 CODE ideas
  6. 少量生成 Tier 3 PARAM ideas
  7. 为每个 idea 写清楚改什么、为什么、改哪里、预期提升、风险
  8. 对每个 idea 做 Red Line Audit
  9. 只有 CLEARED idea 进入候选执行池
 10. 写入 idea_library.md
```

公开 prompt 明确要求 idea 生成按三层优先级来：Tier 1 是架构与跨论文集成，Tier 2 是算法逻辑重写，Tier 3 才是参数调节；还要求从 `research_report.md` 中提取至少 3 个具体技术，作为 Tier 1 idea 写入库中。([GitHub][3])

---

## 7. Red Line Audit：idea 生成后必须自审

AutoSOTA 的 idea 不是生成完就能执行。每个 idea 都要经过红线审计。

公开 prompt 的 Red Line Audit 表大致是：

```markdown
| Idea | R1 | R2 | R3 | R4 | R5 | R6 | Decision |
|------|----|----|----|----|----|----|----------|
| IDEA-001 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | CLEARED |
| IDEA-002 | ✗ R1 | ... | | | | | REJECTED |
```

只有 `CLEARED` 的 idea 能进入执行调度。([GitHub][3])

红线检查包括：

```text
R1 不改 metric 参数
R2 不改评估脚本和 metric 计算逻辑
R3 不硬编码/伪造输出
R4 不牺牲其他重要指标来刷主指标
R5 不污染 train/test split
R6 不修改、过滤、重标注数据集
R7 遵守论文特有约束
```

论文中还说明，初始 Idea Library 生成后必须做一次 Red Line Audit；任何违反任一红线的 idea 都会被标记为 REJECTED，只有 CLEARED idea 可以进入 Phase 3 执行。([arXiv][1])

---

## 8. 执行过程中还会继续生成 idea，不是一开始生成完就结束

这是 AutoSOTA 里很重要但容易忽略的一点：**Idea generation 是持续发生的。**

每轮选择 idea 前，Normal Path 都要求 agent 先做一次 “Continuous Ideation”：

```text
读取 Iteration Log
总结过去几轮什么有效、什么无效
检查哪些 pipeline 部分还没探索
根据 research_report 判断哪些技术更/不更 promising
从最近失败中推断新结构弱点
生成 2-3 个新的 Tier 1 或 Tier 2 idea
追加到 idea_library.md
再跑 Red Line Check
然后才选择本轮 idea
```

公开 prompt 明确要求：每次选择 idea 前都要生成 2-3 个新 idea，而且这些新 idea 必须是 Tier 1 或 Tier 2，不能是 PARAM。([GitHub][3])

所以实际流程不是：

```text
一次性生成 10 个 idea → 挨个跑
```

而是：

```text
初始 idea library
  ↓
每轮实验后更新结果
  ↓
根据结果继续补充新 idea
  ↓
下一轮再选择
```

这更像人类研究者的实验笔记：失败不是结束，而是下一轮假设的来源。

---

## 9. Idea 选择规则：优先结构性，限制调参

在 Normal Path 里，公开 prompt 给了严格的选择优先级：

```text
1. 优先选 Tier 1 / ALGO / CLEARED / PENDING idea
2. Tier 1 用完后，选 Tier 2 / CODE
3. PARAM 只能在两种情况下选：
   - 正处于 Leap Honeymoon Period
   - 所有 Tier 1 和 Tier 2 都已经执行、失败或被拒绝
```

如果 agent 想选 PARAM 但不满足条件，就必须先生成新的 Tier 1 或 Tier 2 idea。([GitHub][3])

这说明 AutoSOTA 的设计者很明确地想避免系统陷入：

```text
lr 改一下
dropout 改一下
threshold 改一下
batch size 改一下
```

这种低维调参循环。

---

## 10. Leap Path 之后的 Honeymoon Period

Leap idea 通常风险高，第一次实验可能不如 baseline。AutoSOTA 为了避免过早放弃结构性创新，引入了 Honeymoon Period。

规则大致是：

```text
如果 LEAP idea 没有立即超过 best score：
  不马上回滚
  保留 leap 改动作为当前工作状态
  允许最多 5 轮后续优化
  这 5 轮可以做局部调参来发挥 leap 潜力

如果 5 轮内产生新 best：
  leap 成功，结束 honeymoon

如果 5 轮后仍没有新 best：
  回滚到 leap 之前的 best commit
```

公开 prompt 中明确写到：Leap 失败后会启动 5-iteration Honeymoon Period，期间继续基于 leap state 演化；如果 5 轮都没有 new best，则回滚到 `_best`。([GitHub][3])

这很像真实科研：一个结构性方法刚加进去时可能还没调好，不能只凭一次实验就否定。

---

## 11. 每轮实验后如何反哺 idea 生成？

每轮执行完后，AutoSOTA 必须更新 `idea_library.md`：

```text
把执行过的 idea 从 PENDING / IN_PROGRESS 改成 SUCCESS 或 FAILED
记录指标变化
记录失败原因或成功原因
新增 2-3 个由本轮观察启发的新 idea
在 Iteration Log 增加一行
```

公开 prompt 明确说，`idea_library.md` 是跨迭代 persistent memory；如果不更新，后续迭代会丢失上下文。它还要求新 idea 尽量是 Tier 1 或 Tier 2，不要随便继续加 PARAM。([GitHub][3])

这让 idea 生成形成闭环：

```text
假设 → 实现 → 实验 → 结果 → 反思 → 新假设
```

---

## 12. 真实例子：STaRFormer 的 Idea Library

公开的 STaRFormer 运行里，`idea_library.md` 包含了很典型的几类 idea：

```text
IDEA-001: 把 checkpoint / early stopping monitor 改成 val/f1
Type: CODE

IDEA-002: 增大 d_model、FFN、层数
Type: PARAM

IDEA-003: 用 Supervised Contrastive Learning 替换 semi-supervised CL
Type: ALGO

IDEA-004: 在 CrossEntropyLoss 中加入 label smoothing
Type: CODE

IDEA-006: masked + unmasked 双视角 SupCon
Type: ALGO

IDEA-008: time-series mixup
Type: ALGO

IDEA-009: 用 attention pooling 替代 CLS token
Type: ALGO

IDEA-012: prototype learning / class centroid regularization
Type: ALGO
```

这些 idea 都包含 Type、Priority、Risk、Description、Hypothesis、Status 和 Result 字段；该文件底部还有 Red Line Audit 和 Iteration Log。([GitHub][4])

这个例子很能体现 AutoSOTA 的风格：不是只调参数，而是混合了 metric-aligned training、loss redesign、architecture tweak、representation learning 和 optimization schedule 等多个层级。

---

## 13. 人工审核模式：Ideas Review

CLI 还支持一个非常实用的模式：先只生成 idea library，不马上优化。

命令类似：

```bash
autosota --repo /path/to/your-clone --review-ideas
```

流程是：

```text
Phase 0：本地环境与 baseline
Phase 1：代码分析
Phase 2：idea 生成
  ↓
写入 idea_library.md
  ↓
暂停，等待人工审核
  ↓
用户可以删除低质量 idea、修改描述、调整优先级、添加自己的 idea
  ↓
按 Enter 后进入 Phase 3
```

CLI 文档明确说明了这个两阶段模式，并且也支持通过 `--ideas-file` 直接注入已有审核好的 idea 文件，跳过重新生成。([GitHub][2])

这说明 AutoSOTA 的 idea 生成虽然自动化，但设计上也允许 human-in-the-loop 审核，尤其适合严肃科研场景。

---

## 14. 用伪代码表示 AgentIdeator

可以把它写成下面这样：

```python
def generate_idea_library(task):
    target = read("paper/target.md")
    paper_context = read_optional("paper/paper.pdf")
    code_analysis = read("memory/code_analysis.md")
    research_report = read_optional("memory/research_report.md")
    priors = read_optional("paper/priors/")
    constraints = extract_constraints(code_analysis, target)

    levers = extract_optimization_levers(code_analysis)
    research_techniques = extract_transferable_methods(research_report, priors)

    candidates = []

    # Tier 1: architecture / cross-paper ideas
    candidates += generate_algo_ideas(
        target=target,
        levers=levers,
        research_techniques=research_techniques,
        constraints=constraints,
        min_count=6,
    )

    # Tier 2: code / algorithmic logic rewrite
    candidates += generate_code_ideas(
        target=target,
        levers=levers,
        code_analysis=code_analysis,
        constraints=constraints,
        min_count=6,
    )

    # Tier 3: parameter tuning, limited
    candidates += generate_param_ideas(
        target=target,
        levers=levers,
        max_count=4,
    )

    audited = []
    for idea in candidates:
        idea.priority = estimate_priority(idea)
        idea.risk = estimate_breakage_risk(idea)
        idea.hypothesis = predict_metric_effect(idea, target)
        idea.implementation_plan = map_to_files_and_functions(idea, code_analysis)
        idea.audit = red_line_check(idea, constraints)

        if idea.audit.passed:
            idea.status = "PENDING"
            idea.decision = "CLEARED"
        else:
            idea.status = "REJECTED"
            idea.decision = "REJECTED"

        audited.append(idea)

    write("memory/idea_library.md", audited)
    return audited
```

迭代阶段再加一个持续反思循环：

```python
def before_each_iteration():
    history = read_iteration_log("idea_library.md")

    if last_3_iterations_are_param(history):
        return generate_leap_idea(history)

    new_ideas = generate_2_or_3_new_non_param_ideas(history)
    audit_and_append(new_ideas)

    return select_next_idea(
        priority_order=["ALGO", "CODE", "PARAM"],
        only_cleared=True,
    )
```

---

## 15. 这个模块真正解决的问题

AgentIdeator 解决的不是“想不到 idea”，而是下面几个更难的问题：

```text
1. 如何让 idea 和主指标强绑定？
2. 如何让 idea 能落到真实代码？
3. 如何避免把作弊手段混入候选池？
4. 如何避免系统一直调参数？
5. 如何把外部文献经验迁移到当前项目？
6. 如何让失败实验转化成下一轮 hypothesis？
7. 如何在大胆结构创新和实验成本之间折中？
```

所以它本质上是一个：

```text
目标约束 + 代码理解 + 文献迁移 + 风险分级 + 红线审计 + 持续反思
```

组成的科研假设生成器。

---

## 16. 我对这个设计的评价

我认为 AutoSOTA 的 Idea 生成部分最有价值的设计有三个。

第一，它把 idea 从自然语言建议变成了**可执行实验单元**。每个 idea 都要包含改什么、为什么、改哪里、预期影响、风险和状态。

第二，它明确压制纯调参，优先鼓励 ALGO 和 CODE 级别的结构性探索。这比普通 AutoML 更接近人类研究员的工作方式。

第三，它把 idea library 当作长期记忆，而不是一次性候选列表。每轮结果都会改变后续 idea 的生成和选择。

但也要注意：Red Line Audit 很大程度上还是依赖 LLM 判断，不能保证每个 CLEARED idea 都真的科学有效。尤其是一些靠后处理、替换输出字段、调整评估边界附近逻辑的 idea，实际科研使用时仍需要人工复核可比性。最稳妥的做法是开启 `--review-ideas`，在人类确认 idea library 后再让系统进入自动优化阶段。

[1]: https://arxiv.org/html/2604.05550v1 "AutoSOTA: An End-to-End Automated Research System for State-of-the-Art AI Model Discovery"
[2]: https://github.com/tsinghua-fib-lab/AutoSOTA/blob/main/cli_guide.md "AutoSOTA/cli_guide.md at main · tsinghua-fib-lab/AutoSOTA · GitHub"
[3]: https://github.com/tsinghua-fib-lab/AutoSOTA/blob/main/paper-83-STaRFormer/optimization_runs/logs/master_prompt.md "AutoSOTA/paper-83-STaRFormer/optimization_runs/logs/master_prompt.md at main · tsinghua-fib-lab/AutoSOTA · GitHub"
[4]: https://github.com/tsinghua-fib-lab/AutoSOTA/blob/main/paper-83-STaRFormer/optimization_runs/memory/idea_library.md "AutoSOTA/paper-83-STaRFormer/optimization_runs/memory/idea_library.md at main · tsinghua-fib-lab/AutoSOTA · GitHub"
