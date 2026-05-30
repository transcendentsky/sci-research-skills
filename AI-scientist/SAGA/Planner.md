Planner

## 1\. Planner 的定位：它规划“目标”，不是规划“动作”

论文中 Planner 的定义很直接：它在每一轮把高层科学目标分解成具体、可计算、可优化的 objectives。输入包括优化目标、可选的领域背景信息，以及上一轮 Analyzer 的分析报告；输出是一组完整 objective specifications，后续由 Implementer 和 Optimizer 使用。[arXiv](https://arxiv.org/html/2512.21782v2)

所以它和传统 agent planner 不太一样。传统 planner 常常输出 action plan，比如“先检索文献、再跑实验、再写代码”。SAGA 的 Planner 输出的是：

JSON

```
{  "name": "qed_drug_likeness",  "description": "衡量候选分子的 drug-likeness，说明取值范围、计算方式、好坏含义",  "optimization_direction": "maximize",  "weight": 1.0,  "reasoning": "为什么本轮需要这个目标"}
```

这个设计的关键是：Planner 只负责提出**可验证、可实现、可优化**的目标规格，不直接负责实现打分代码，也不直接生成候选。

---

## 2\. Planner 的输入设计

论文和代码里 Planner 的输入可以分成五类。

第一类是 **high-level goal**，也就是自然语言科学任务，例如“设计新的、安全、可合成的抗生素”。SAGA 会把 goal 作为贯穿所有迭代的“科学宪章”，Planner 和 Analyzer 每轮都要对照它来判断目标是否偏离。[arXiv](https://arxiv.org/html/2512.21782v2)

第二类是 **context information**，也就是领域背景、硬约束、偏好、实验可行性等。例如抗生素任务里，context 会说明结构新颖性、人类细胞安全性、候选需要接近可购买化学空间等。论文说 goal 和 context 会在每一轮传给 Planner 和 Analyzer，用于约束目标演化方向。[arXiv](https://arxiv.org/html/2512.21782v2)

第三类是 **initial objectives**。如果科学家已经有可靠的初始评分函数，可以直接提供；Planner 第一轮会被要求保留这些初始目标，Implementer 也不会重复实现已有 scorer。[arXiv](https://arxiv.org/html/2512.21782v2)

第四类是 **previous analysis report**。从第二轮开始，Analyzer 会把上一轮候选群体的统计趋势、失败模式、目标冲突、具体候选问题写成报告；Planner 读取这个报告后决定保留、修改、删除或新增哪些目标。[arXiv](https://arxiv.org/html/2512.21782v2)

第五类是 **实现失败反馈**。如果 Implementer 判断某个目标无法可靠实现，系统会把“哪些目标无法实现以及原因”返回给 Planner，让 Planner 重新规划一组更可计算的目标。这个 Planner-Implementer retry loop 会持续到所有目标都有 scoring functions，或者达到最大重试次数。

## 3\. Planner 的输出格式：目标必须是“可计算对象”

SAGA 的 Objective 不只是自然语言建议，而是一个结构化对象。论文的实现细节中说，Objective 可以是三类：candidate-wise objective、population-wise objective、filter objective。candidate-wise 给每个候选单独打分；population-wise 对整个候选群体打分，例如多样性；filter 则是二元约束，用来剔除不合格候选。每个 Objective 包含优化方向和可选权重，filter 目标不需要 maximize/minimize。[arXiv](https://arxiv.org/html/2512.21782v2)

公开代码中的 Planner prompt 进一步规定：目标必须 specific and measurable，必须能通过 Python、库、工具或模型实现，必须直接服务于优化目标；输出要包含 objective name、description、optimization direction、可选 weight、reasoning，以及总体 reasoning。代码还要求 description 说明目标测什么、取值范围、如何计算、什么分数好或坏，如果 Analyzer 报告里包含实现建议，也要写进 description，传给 scorer creator / Implementer。[GitHub+1](https://github.com/btyu/SAGA/raw/refs/heads/main/modules/shared/planner/general_planner.py)

这意味着 Planner 输出的不是“我们应该考虑安全性”这种空泛建议，而应该是类似：

```
toxicity_safety_chemprop:  类型：candidate-wise  方向：maximize  描述：用某个毒性预测模型评估候选分子的 mammalian-cell safety，       输出 0-1 分数，越高越安全。  理由：上一轮活性提高但安全性下降，需要恢复安全性压力。
```

或者：

```
molecular_weight_filter:  类型：filter  描述：保留分子量在 150-500 Da 的小分子候选，过滤过大或过小的结构。  理由：上一轮高活性候选复杂度上升，导致 drug-likeness 下降。
```

---

## 4\. 第一轮 Planner：先做高层策略，再给第一组目标

代码里 GeneralPlanner 支持一个 `do_high_level_planning` 配置，默认开启。开启时，Planner 在第一轮之前会先生成一个自然语言的 high-level optimization strategy：识别潜在计算目标，设计多轮优化策略，区分早期和后期哪些目标更重要，并分析目标之间的 trade-off。[GitHub+1](https://github.com/btyu/SAGA/raw/refs/heads/main/modules/shared/planner/general_planner.py)

随后第一轮目标选择会基于这个高层策略。如果用户提供了初始 objectives，Planner 会被要求原样包含它们；如果设置了 `max_objectives`，Planner 只能在最大目标数量内增加额外目标。公开代码中也有 `max_objectives`、`support_filter`、`support_population_wise`、`enable_human_feedback`、`requires_objective_weights` 等配置项，用来控制 Planner 输出空间。[GitHub+1](https://github.com/btyu/SAGA/raw/refs/heads/main/modules/shared/planner/general_planner.py)

这个设计很重要：它避免第一轮就把所有可能目标都塞进去。代码 prompt 明确提醒 Planner “focus on a few critical objectives per iteration”，因为一次提出太多目标会压垮优化器、降低效果。[GitHub](https://github.com/btyu/SAGA/raw/refs/heads/main/modules/shared/planner/general_planner.py)

---

## 5\. 后续轮次 Planner：基于 Analyzer 报告做“目标演化”

从第二轮开始，Planner 的核心动作是 **objective revision**。公开代码的 prompt 明确说：Planner 可以 retain、modify、remove previous objectives，也可以 introduce new ones；它必须根据上一轮分析结果选择“当前最必要”的目标，而不是列出所有可能目标。[GitHub](https://github.com/btyu/SAGA/raw/refs/heads/main/modules/shared/planner/general_planner.py)

这就是“goal-evolving”的含义：Planner 不只是往目标列表里加东西，而是会做几种操作：

1. **新增目标**：发现当前 reward 缺失某个关键科学属性，就加入新 objective。
    
2. **调整权重**：某个目标已经优化得不错，或者压制了其他目标，就降低权重；某个短板严重，就提高权重。
    
3. **加硬约束或 filter**：发现候选落入不现实空间，例如分子量过大、结构不稳定、CDR3 不满足结构约束，就加入 filter。
    
4. **设置阈值或截断**：避免单一指标被过度优化。论文在材料设计里提到，SAGA 会对某些指标设置合理阈值，如 HHI score 低于 1500、energy above hull 低于 0.1 eV/atom，从而防止某个目标过度优化牺牲整体性能。[arXiv](https://arxiv.org/html/2512.21782v2)
    
5. **替换旧目标**：如果新目标更贴近真实科学需求，可以 supersede previous objectives。例如材料任务里，SAGA 引入 Elemental Criticality Index 来更直接惩罚稀土元素，可能比原来的 HHI score 更适合某些材料需求。[arXiv](https://arxiv.org/html/2512.21782v2)
    
6. **构造 composite objective**：把多个竞争性质组合到同一个目标里，显式表达 trade-off，例如磁各向异性能、饱和磁化强度和 magnetic hardness parameter 的组合目标。[arXiv](https://arxiv.org/html/2512.21782v2)
    

我觉得这部分是论文最关键的设计：Planner 并不是“越多目标越好”，而是动态重塑 reward landscape，让 Optimizer 下一轮搜索落在更科学、更可验证的区域。

---

## 6\. Planner 与 Implementer 的闭环：防止目标“说得好但算不出来”

Planner 提出的目标必须交给 Implementer 实现。论文说 Implementer 会先尝试把目标匹配到已有 scoring functions；如果找不到，就会调研计算方法、软件包或模型，写成 Python code，并在标准化 Docker 环境中测试。[arXiv](https://arxiv.org/html/2512.21782v2)

如果 Implementer 认为某个目标不可计算或不可靠，会通知 Planner 修改方案。执行流程里明确有一个 retry loop：未实现目标会被记录，并把失败原因传回 Planner；Planner 再提出更符合可计算能力的目标。[arXiv](https://arxiv.org/html/2512.21782v2)

这使 Planner 的设计不是“LLM 随口提科学目标”，而是被 scoring-function feasibility 约束住。一个目标要进入 Optimizer，必须先变成能批量评分候选的函数。

---

## 7\. Planner 与 Analyzer 的闭环：Analyzer 负责诊断，Planner 负责改目标

Analyzer 的作用是为 Planner 提供“为什么要改目标”的证据。论文说 Analyzer 会从两个角度评估：第一，统计每个 objective 的均值、方差、极值和趋势，识别收敛、停滞或目标冲突；第二，写代码并使用领域工具分析候选的结构或性质，找出当前目标没有覆盖的失败模式。最后输出包含 overview、performance analysis、issues and concerns、strategic recommendations 的结构化报告，作为下一轮 Planner 的关键参考。[arXiv](https://arxiv.org/html/2512.21782v2)

所以 Planner 的智能来自两个来源：一是 LLM 的领域推理，二是 Analyzer 给出的 population-level evidence。它不是盲目新增目标，而是根据上一轮候选的真实表现修改目标。

## 8\. 三种人类参与模式下 Planner 的行为

SAGA 有三种 autonomy levels。Co-pilot 模式下，人类科学家会和 Planner、Analyzer 都互动，可以接受或修改 Planner 的新目标；Semi-pilot 模式下，人类只审阅 Analyzer 阶段，Planner 根据人类反馈后的分析报告自动规划；Autopilot 模式下，Planner、Analyzer、Implementer、Optimizer 全部自动运行。[arXiv](https://arxiv.org/html/2512.21782v2)

这意味着 Planner 不是固定“全自动”的。它可以作为人类专家的 objective-design assistant，也可以在目标和评估管线足够成熟时自动运行。论文认为这种设计让科学家可以在需要时介入，同时保留自动探索目标空间的能力。