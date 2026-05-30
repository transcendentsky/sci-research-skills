有。DeepScientist 里确实有**自动生成/筛选 research idea** 的部分，核心入口是 `src/skills/idea/SKILL.md` 这个 **idea stage skill**。不过它不是传统意义上一个硬编码的 `idea_generator.py`，而是一套由 LLM runner 执行的 **SOP / prompt workflow**：系统在合适阶段把 `idea` skill 注入 prompt，agent 读 baseline、论文、实验结果、memory 和代码，然后生成候选方向、筛选、记录，并通过 `artifact.submit_idea(...)` 把被选中的 idea 固化成后续实验线。DeepWiki 对执行层的描述也说明，DeepScientist 的 agent turn 是由 Prompt Builder、LLM runner 和 MCP 工具把自然语言推理映射到文件、memory、artifact、bash 执行上的；其中 `artifact` 明确包含 `submit_idea`，用于记录新的研究假设。([DeepWiki][1])

## 1. 什么时候触发 idea 生成？

`idea` skill 的使用条件很明确：当 **baseline 已经接受**、**metric contract 已经存在**，但下一条研究路线还没确定，或者当前路线失败需要新的可证伪方向时，就使用 `idea`。反过来，如果 baseline gate 还没解决、当前研究状态太旧或冲突、下一步明显该写作/评审/收尾，就不该进入 idea 阶段。([GitHub][2])

它的目标也不是“多想几个点子”，而是把当前 baseline 和 problem frame 转成**具体、文献支撑、前沿感知、可测试**的研究方向；如果任务不是论文导向，而是 algorithm-first 优化任务，`idea` 可能只产出一个小的 `2-3` 个 method brief 候选，然后交给 `optimize` 继续做 ranking / promotion / bounded search。([GitHub][3])

---

## 2. idea 自动生成的主流程

可以把它理解成一个 **grounding → divergent generation → convergence → handoff** 的流程。

```text
baseline / metric / code / prior results
        ↓
objective contract
        ↓
current board packet
        ↓
limitation / contradiction / novelty source
        ↓
memory sweep + literature sweep
        ↓
bounded brainstorming: 6-12 raw ideas
        ↓
collapse to 2-3 serious candidates, max 5
        ↓
pre-idea draft for top 1-3
        ↓
selection gate scoring
        ↓
selected_idea.md + artifact.submit_idea(...)
        ↓
experiment / optimize
```

具体看源码里的 `Control workflow`，它要求先写 `objective_contract.md`，明确真实目标、可信 proxy、false-progress signals 和硬约束；再写 `current_board_packet.md`，压缩当前 incumbent、最新关键结果、active blocker 和 stale routes；然后从最重要的 contradiction、anomaly、bottleneck 或 failure region 出发，而不是从某个“我喜欢的机制”出发。([GitHub][2])

之后它要求在 serious idea 之前做 broad, history-aware literature search，覆盖直接领域前沿论文、基础论文、最强近邻竞争方法，以及可能迁移机制的跨领域论文；文档还明确说，在 durable survey 和 closest-prior-work comparison 没更新到足以判断 novelty / feasibility 之前，不要 promote 甚至 serious shortlist 新 idea。([GitHub][2])

---

## 3. 候选 idea 是怎么“生成”的？

生成不是无约束脑暴，而是先选 idea family mix。至少考虑这些路线类型：

| 路线类型                    | 含义                             |
| ----------------------- | ------------------------------ |
| `mechanism-family`      | 新机制、新模型、新算法思路                  |
| `objective-family`      | 改训练目标、ranking 目标、优化目标          |
| `measurement-family`    | 改 evaluator、验证视角、可信指标          |
| `infrastructure-family` | 改吞吐、batching、staging、迭代速度等系统约束 |

然后才进入 bounded brainstorming。官方 controlled brainstorming playbook 要求默认生成 `6-12` 个 raw ideas，再压缩成 `2-3` 个 serious candidates，最多 `5` 个；并且候选要有明显差异，例如 incumbent 的局部改进、正交替代方案、objective/measurement 层改动、或 infrastructure/iteration-speed 路线。([GitHub][4])

`idea` skill 里还定义了一组 ideation lenses，用来避免 agent 只做“模块替换”：abstraction ladder、contradiction hunting、`why now / what changed`、analogy transfer、constraint manipulation、negation / inversion、composition / decomposition、adjacent possible、stakeholder rotation、simplicity test 等。发散阶段要求生成 compact but varied raw slate，通常 `6-12` 个 idea，并且先不要过早打分；每个 raw idea 至少要写出一句话 hypothesis、目标 limitation、why now、closest prior overlap / novelty risk，以及它是 conservative / higher-upside / elegance-first 哪一类。([GitHub][3])

---

## 4. 生成后怎么筛选？

筛选非常重。`idea` skill 明确要求“generate first, judge second”，但收敛时要从 raw slate 缩成 serious frontier，通常 `2-3` 个候选，最多 `5` 个。过滤标准包括：能否两句话讲清楚、问题是否重要、为什么现在值得做、机制是不是 ornamental complexity、当前 repo 和资源能否诚实测试、即便不完全 novel 是否仍有 research value。([GitHub][3])

然后进入 pre-idea draft。对 top `1-3` 个 serious candidates，系统要写 compact pre-idea draft，暴露 hidden assumptions、local-optimum lock-in risk、strongest outside-family alternative、strongest rejection case、cheapest falsification path。源码明确说，不要从 brainstorming notes 直接跳到 final idea submission；至少 winning candidate 要先写 draft、和 incumbent 及外部 family/assumption-reversal alternative 比较，再被 revise / reject / promote。([GitHub][2])

最后通过 `selection-gate.md`。它要求给 serious candidate 做 value / feasibility screen，包括 importance、novelty、feasibility、verifiability、paper/report potential、failure value、breakthrough or boundary-changing potential；还有一个 `0/1/2` 的轻量 quality gate：novelty、falsifiability、feasibility、evidence quality、constraint fit，总分低于 `7/10` 就不能 promote。([GitHub][5])

---

## 5. 被选中的 idea 记录成什么？

最终 selected idea 不是一句话，而是一个可以交给 `experiment` 的 handoff contract。至少要包含：

```text
stable idea id
two-sentence pitch
falsifiable claim tied to metric and direction
why now
code-level plan
minimal experiment
literature relation and evidence pointers
References / Bibliography
strongest alternative hypothesis
strongest likely objection
anti-win condition
abandonment condition
next stage
```

`idea` skill 要求 selected package 显式写出它针对的 contradiction / gap / anomaly / bottleneck、文献覆盖、novelty type、目标 limitation、真实 objective、pre-idea draft、为什么它现在赢、为什么不是装饰性 tweak、core hypothesis、mechanism sketch、strongest falsification experiment、minimal validation 和 abandonment condition。([GitHub][2])

这些东西会落盘到类似：

```text
artifacts/idea/objective_contract.md
artifacts/idea/current_board_packet.md
artifacts/idea/literature_survey.md
artifacts/idea/related_work.md
artifacts/idea/limitations.md
artifacts/idea/candidates.md
artifacts/idea/pre_idea_drafts/<candidate_id>.md
artifacts/idea/selected_idea.md
artifacts/idea/research_outline.md
```

源码的 `Required durable outputs` 也写到，idea stage 通常要留下 objective contract、current board packet、limitations analysis、literature survey、survey delta、related-work map、novelty/value audit、`2-5` 个 candidate ideas、selected idea 或显式 rejection、pre-idea draft、memory cards、idea artifact 和 decision artifact。([GitHub][3])

---

## 6. 它和实验闭环怎么连接？

被选中的 idea 通常会通过 `artifact.submit_idea(mode='create', ...)` 固化。`optimize` skill 里把 idea 对象进一步分成三层：`candidate brief`、`durable optimization line`、`implementation-level candidate attempt`。其中 candidate brief 可以用 `artifact.submit_idea(..., submission_mode='candidate')` 记录但不开分支；durable optimization line 用 `artifact.submit_idea(..., submission_mode='line')`，会打开真实 branch/worktree，成为正式优化路径。([GitHub][6])

所以 idea 的生命周期大概是：

```text
raw idea
  → serious candidate
  → pre-idea draft
  → selected idea
  → artifact.submit_idea(...)
  → branch / canvas node / experiment or optimize
  → result enters memory
  → 下一轮 idea 继续利用成功/失败经验
```

这也解释了它为什么不是简单“生成灵感”：README 中文版写到系统会“基于已有结果提出下一轮假设”，开分支、做消融、比对结果、记录结论，并让失败路线也成为资产。([GitHub][7])

---

## 7. 论文层面的“自动 idea 生成”更像 BO + Findings Memory

如果看 DeepScientist 论文，它把科学发现形式化成一个 goal-driven Bayesian Optimization 问题：候选研究方法空间是 `I`，每个方法有一个昂贵的黑盒真实价值函数 `f(I)`，目标是找到最大化 `f` 的最优方法。论文明确说，传统 BO 不能直接解决“高质量科学假设如何生成”这个瓶颈，因此需要把 creative ideation 和 sample-efficient optimization 结合起来。([arXiv][8])

论文中的第一阶段叫 **Strategize & Hypothesize**：系统分析 Findings Memory，必要时用检索模型选 Top-K findings；这些 records 大多一开始是未验证的 Idea Findings；系统识别已有知识的 limitation，并生成新的假设集合 `P_new`。随后用低成本 surrogate model，也就是 LLM Reviewer，给每个候选 finding 打一个结构化向量 `V = <utility, quality, exploration>`，每项是 0 到 100 分；这些 hypothesis 和估值会初始化成 Findings Memory 里的 Idea Finding。([arXiv][8])

下一步 **Implement & Verify** 则用 UCB acquisition function 在 exploitation 和 exploration 之间权衡：`utility`、`quality` 表示 exploitation，`exploration value` 表示 exploration，最高分 finding 被提升为 Implement Finding，然后由 coding agent 在现有 SOTA repo 上实现并跑实验，实验结果再写回 memory，形成闭环。([arXiv][8])

---

## 结论

所以答案是：**有，而且是系统的关键部分。**
但要分清两层：

一层是**开源项目里的实现形态**：`idea` 是一个 stage skill，由 LLM 按严格 SOP 自动完成 literature-grounded ideation、候选生成、pre-draft、筛选、选择、artifact 记录和 handoff；它更像“prompt + tools + artifact/memory + Git branch”的研究路线生成器，不是一个独立硬编码算法模块。

另一层是**论文里的算法抽象**：DeepScientist 把 idea 生成放进 Bayesian Optimization 闭环里，用 Findings Memory 提供历史上下文，用 LLM Reviewer 作为 surrogate 估计候选 idea 的 utility / quality / exploration，再用 UCB 选择值得投入真实实验的候选。

[1]: https://deepwiki.com/ResearAI/DeepScientist/3-prompt-system-and-skills "Agent Execution Engine | ResearAI/DeepScientist | DeepWiki"
[2]: https://github.com/ResearAI/DeepScientist/blob/main/src/skills/idea/SKILL.md "DeepScientist/src/skills/idea/SKILL.md at main · ResearAI/DeepScientist · GitHub"
[3]: https://raw.githubusercontent.com/ResearAI/DeepScientist/main/src/skills/idea/SKILL.md "raw.githubusercontent.com"
[4]: https://raw.githubusercontent.com/ResearAI/DeepScientist/main/src/skills/idea/references/controlled-brainstorming-playbook.md "raw.githubusercontent.com"
[5]: https://raw.githubusercontent.com/ResearAI/DeepScientist/main/src/skills/idea/references/selection-gate.md "raw.githubusercontent.com"
[6]: https://github.com/ResearAI/DeepScientist/blob/main/src/skills/optimize/SKILL.md "DeepScientist/src/skills/optimize/SKILL.md at main · ResearAI/DeepScientist · GitHub"
[7]: https://github.com/ResearAI/DeepScientist/blob/main/README_ZH.md "DeepScientist/README_ZH.md at main · ResearAI/DeepScientist · GitHub"
[8]: https://arxiv.org/pdf/2509.26603 "DeepScientist: Advancing Frontier-Pushing Scientific Findings Progressively"
