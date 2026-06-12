# Implementer

Implementer 可以理解成 SAGA 里的 **“目标函数工程师 / scorer 生成器”**：Planner 说“下一轮应该优化什么”，Implementer 负责把这个自然语言目标变成 **Optimizer 能直接调用的可执行评分函数**。

它具体做法大概是下面这条链路：

## 1. 输入：Planner 给出的 objective 规格

Planner 输出的不是代码，而是类似这样的目标描述：

```text
objective_name: metabolic_stability
description: Penalize molecules containing metabolically labile groups such as primary amines, phenols, and morpholines.
direction: maximize
weight: 0.2
type: candidate-wise
```

论文里说，SAGA 的 objective 包含三个关键信息：要评价什么、优化方向是 maximize/minimize，和多目标聚合里的权重。objective 可以是 candidate-wise、population-wise，也可以是 binary filter。([arXiv][1])

## 2. 先查已有 scorer，而不是每次都写新代码

Implementer 收到 objective 后，第一步不是直接生成代码，而是先判断：

这个目标是否已经有可用的 scoring function？

来源包括：

已有初始目标自带的 scorer；
前几轮 SAGA 已经实现过的 scorer；
任务代码库里预置的 scorer。

匹配方式不是简单字符串匹配，而是用 **LLM-based pairwise evaluation / semantic similarity** 比较 objective 描述，看新目标和已有 scorer 是否语义等价或足够接近。论文方法部分明确写到：Implementer 会先尝试把新 objective 匹配到已有 scoring functions。([arXiv][1])

比如 Planner 提出：

```text
Improve drug-likeness
```

Implementer 可能直接复用已有的 QED scorer，而不是重新写一个。

## 3. 如果没有现成 scorer，就自动研究并生成代码

找不到匹配项时，Implementer 会进入“新 scorer 创建”流程。论文把它拆成三步：
第一，基于网络/文献/软件包信息寻找相关计算方法、模型或工具；第二，把这些信息合成为符合标准接口的 Python 代码；第三，用依赖环境和 sample candidates 测试实现。([arXiv][1])

也就是说，它做的不是“凭空写一个分数”，而是把自然语言目标落到具体计算代理指标上。例如：

```text
metabolic_stability
```

可能被实现成：

```python
@scorer(name="metabolic_stability")
def score_metabolic_stability(samples: List[str]) -> List[Optional[float]]:
    ...
```

然后内部用 RDKit 检测某些代谢不稳定基团、结构警示片段或经验规则，输出每个分子的分数。论文图 1 里也展示了类似 `@scorer(name="metabolic_stability")` 的接口形式。([arXiv][2])

## 4. scorer 有统一接口

SAGA 里 scorer 不是随便写个脚本，而是要满足统一输入输出协议：

输入是候选对象的领域表示，例如：

```text
SMILES 分子字符串
DNA sequence
nanobody sequence / structure result
materials composition / crystal structure
process flowsheet representation
```

输出是：

```text
float score
bool filter result
population-level statistic
```

论文定义 scoring function 时说，它们接受 candidate representation，返回数值分数或布尔 filter，并作为 Model Context Protocol module 实现。([arXiv][1])

所以 Optimizer 后面只需要调用 scorer，不需要关心它内部是 RDKit、AlphaFold/Boltz2、Enformer、DFT proxy，还是流程模拟器。

## 5. 在 Docker 隔离环境里运行和验证

这是 Implementer 很关键的一点：新生成的 scoring function 会被部署到 **隔离 Docker 容器**里，带上明确依赖，避免环境冲突，也减少不安全代码风险。论文说所有 scorer，包括复用的和新建的，都会放进隔离 Docker 容器，并指定依赖。([arXiv][1])

GitHub README 也说明 SAGA 需要 Linux/GPU/Docker，并且 scoring functions 和 Claude Code 会在 Docker 里运行；仓库结构里 `modules/shared/scorer_creator/` 就是 Implementer 的实现位置。([GitHub][3])

## 6. 输出：带 scorer 的 objectives

Implementer 最终输出的不是单独代码，而是“已经绑定评分函数的 objectives”，给 Optimizer 使用：

```python
Objective(
    name="metabolic_stability",
    direction="maximize",
    weight=0.2,
    scorer=score_metabolic_stability
)
```

之后 Optimizer 对每个候选调用这些 scorer，得到多个目标分数，再按权重聚合，选择下一代候选。

## 7. 一个完整例子：抗生素里的 metabolic stability

抗生素任务中，Analyzer 发现候选分子虽然抗菌预测分高，但 drug-likeness 差，并且有一些代谢不稳定结构，比如 primary amines、phenols、morpholines。随后 Planner 提出新的 metabolic stability 目标；论文说 Planner 定义并实现了新的 objective functions 来评估 metabolic stability，后来专家检查确认其合理性。([arXiv][1])

这里 Implementer 实际承担的是：

```text
“减少代谢不稳定基团”
        ↓
查找/归纳 medicinal chemistry 规则
        ↓
写成 RDKit 可执行 scorer
        ↓
测试 sample molecules
        ↓
交给 Optimizer 作为下一轮 reward 的一部分
```

## 8. 和 Planner / Analyzer 的区别

三者分工可以这样理解：

```text
Analyzer：发现问题
例：当前分子活性高，但 drug-likeness 差，很多 phenol / amine。

Planner：提出新目标
例：加入 metabolic_stability，降低代谢不稳定基团。

Implementer：把目标变成代码
例：写一个 scorer，检测这些 substructure 并返回稳定性分数。
```

所以 Implementer 的核心价值是：**把科学家的软约束、经验判断、自然语言目标，转成可重复调用、可组合、可优化的计算目标函数。**

[1]: https://arxiv.org/html/2512.21782v2 "Accelerating Scientific Discovery with Autonomous Goal-evolving Agents"
[2]: https://arxiv.org/pdf/2512.21782?utm_source=chatgpt.com "Accelerating Scientific Discovery with Autonomous Goal-evolving Agents"
[3]: https://github.com/btyu/SAGA "GitHub - btyu/SAGA · GitHub"

# Analyzer

Analyzer 可以理解成 SAGA 里的 **“结果审稿人 / 失败模式诊断器”**。它不负责生成候选，也不直接改目标函数；它负责看 Optimizer 这一轮产出的候选是否真的符合科研目标，哪里在“钻空子”，然后把可操作的改进建议交给 Planner。

SAGA 官方 README 对四个模块的定义里，Analyzer 的职责是 **evaluates optimization progress and provides actionable suggestions for the next iteration**，也就是评估优化进展并给下一轮提出可执行建议；论文也说它会 examine optimization results and identify areas for improvement。([GitHub][1]) ([arXiv][2])

## 1. Analyzer 的输入是什么

Analyzer 通常会拿到这一轮优化后的几类信息：

```text
1. 当前任务总目标
   例如：设计新型抗生素 / HepG2-specific enhancer / PD-L1 nanobody

2. 当前 objectives 列表
   例如：抗菌活性、新颖性、毒性、可合成性、QED 等

3. Optimizer 生成的候选集合
   例如 top-100 分子、top DNA sequences、top nanobody candidates

4. 每个候选在各个 scorer 上的分数
   例如 activity score、toxicity score、novelty score、GC content、motif enrichment

5. 候选的可解释特征
   例如 SMILES 子结构、DNA motif、CDR loop、材料组成、流程图结构

6. 人类专家反馈，取决于模式
   co-pilot：专家参与 Analyzer 和 Planner
   semi-pilot：专家只审 Analyzer 输出
   autopilot：Analyzer 自己做判断
```

论文和 README 都强调 SAGA 有三种人机参与模式：co-pilot、semi-pilot、autopilot；其中 semi-pilot 是人类只审 Analyzer 输出，autopilot 是全自动。([arXiv][2]) ([GitHub][1])

## 2. Analyzer 做的核心事情：找“高分但不好”的模式

Analyzer 的关键不是简单排序，而是找出：

```text
为什么当前高分候选可能仍然不好？
当前 objectives 漏掉了什么约束？
Optimizer 是不是在利用 proxy 的漏洞？
哪些候选特征在 top candidates 中异常富集？
哪些指标之间出现 trade-off？
下一轮应该新增、删除、加强或弱化什么 objective？
```

这就是 SAGA 解决 reward hacking 的核心环节。论文开头明确指出，固定目标优化容易让模型利用 objective 的近似误差，生成“分数很高但实际不理想”的候选；SAGA 的外层循环就是通过分析优化结果、提出新目标、再实现新 scoring function 来缓解这个问题。([arXiv][2])

## 3. Analyzer 的基本流程

可以把 Analyzer 的工作拆成 5 步：

### 第一步：挑出代表性候选

它通常不会只看一个 best candidate，而是看 top-k，比如 top-20、top-50、top-100。原因是单个候选可能是偶然的，而 top-k 中反复出现的结构或属性，更像是优化器系统性偏差。

例如抗生素任务里，图示例子是：

```text
40% of top-100 candidates contain metabolically labile morpholine.
```

也就是 top-100 中 40% 都含有可能导致代谢不稳定的 morpholine 子结构。([arXiv][3])

### 第二步：对候选做结构/属性解释

不同领域的解释方式不一样：

```text
小分子：看 SMILES、官能团、PAINS、BRENK、QED、SA、毒性、已知抗生素相似度
DNA：看 cell-type expression、motif enrichment、GC content、序列复杂度、Hamming diversity
nanobody：看 CDR 序列、结构置信度、接触界面、developability、氢键/盐桥
材料：看组成元素、供应链风险、能量稳定性、硬度、模量、Pugh ratio
化工流程：看产品纯度、回流比例、设备成本、物料流强度、流程复杂度
```

Analyzer 的作用是把这些低层分数和结构特征总结成“科研上可理解的问题”。

### 第三步：诊断失败模式

它会判断当前优化是否出现以下问题：

```text
1. proxy hacking
   分数很高，但实际不符合科研目标。

2. missing constraint
   初始目标漏掉了重要约束。

3. objective imbalance
   某个目标权重太强，压制了其他目标。

4. diversity collapse
   top candidates 太相似，缺乏探索。

5. undesirable motif enrichment
   某些不良结构、motif 或流程单元在高分候选中过度出现。

6. practical infeasibility
   候选理论上好，但难合成、难表达、不稳定、成本高或不可操作。
```

论文对 SAGA 的定位正是：目标函数一开始通常不完整，科学家需要根据中间结果不断调整 objectives；SAGA 尝试自动化这个“看结果、发现问题、改目标”的过程。([arXiv][2])

## 4. Analyzer 的输出是什么

Analyzer 输出的不是新 scorer 代码，而是 **结构化分析报告 + actionable suggestions**。大概长这样：

```text
Observation:
Top candidates achieve high antibacterial activity, but many contain metabolically labile morpholine groups.

Evidence:
40% of top-100 candidates contain morpholine-like substructures.

Concern:
This may reduce metabolic stability and drug-likeness, even though current score is high.

Suggested action:
Add a metabolic stability objective or a substructure penalty for morpholine-like groups.

Priority:
High.

Rationale:
The current objectives do not sufficiently penalize metabolically unstable motifs.
```

然后 Planner 会基于这个建议提出新的 objective，比如：

```text
Add metabolic_stability objective.
Add morpholine substructure penalty.
Increase weight on drug-likeness.
Add GC-content penalty.
Add motif-enrichment objective.
```

再交给 Implementer 去写成 scorer。

## 5. 例子 1：抗生素设计里的 Analyzer

抗生素任务最典型。Optimizer 可能生成 activity score 很高的分子，但这些分子可能有药物化学问题，比如：

```text
分子太像 soap / surfactant
drug-likeness 差
代谢不稳定
含有 morpholine、primary amine、phenol 等问题子结构
分子量或极性不合理
```

论文图示里，Analyzer 在 autopilot 模式下会指出：

```text
Top-scoring candidates contain metabolically labile morpholine.
40% of top-100 candidates contain metabolically labile morpholine.
```

这会触发 Planner 提出类似 morpholine penalty 或更通用的 metabolic stability objective。([arXiv][3])

这里 Analyzer 的价值是：**不是看到 activity 高就结束，而是发现 activity scorer 被优化器利用了，候选虽然高分但药物化学质量差。**

## 6. 例子 2：DNA enhancer 设计里的 Analyzer

在 functional DNA sequence 任务中，Analyzer 会比较 SAGA-Opt 和 SAGA 生成的 enhancer 差异。论文明确提到，他们用 Analyzer 来检查只使用初始目标的 SAGA-Opt 与 autopilot SAGA 生成 enhancer 的差异。([arXiv][2])

它可能发现：

```text
目标细胞 HepG2 表达高，但非目标细胞表达也高
HepG2-specific motif 不够富集
GC content 不合理
序列复杂度或稳定性不好
生成序列过于相似
```

于是下一轮目标可能变成：

```text
增加 hepatocyte_motif_enrichment
增加 dna_gc_penalty
提高 specificity 权重
增加 sequence diversity constraint
```

也就是说，Analyzer 不只是看“表达预测分数”，还会看这个序列是否像一个真正合理的、细胞类型特异性的 regulatory element。

## 7. 例子 3：nanobody 设计里的 Analyzer

nanobody 任务中，Analyzer 会看设计出的 CDR loop 和 PD-L1 结合结构是否真的可信。它可能检查：

```text
iPTM / pTM 是否高
PAE 是否低
CDR-epitope contacts 是否足够
氢键、盐桥、SASA 是否合理
ProteinMPNN score 是否支持稳定折叠
developability 是否有问题
CDR 序列是否过于相似
```

如果发现 top candidates 虽然 docking 或结构分高，但 developability 差、界面接触不合理、CDR 多样性塌缩，就会建议 Planner 加入或调整相应目标。

## 8. 例子 4：材料和化工流程里的 Analyzer

材料任务里，Analyzer 会看候选是否只是在某个代理指标上好，比如硬度高，但实际可能：

```text
energy above hull 太高，不稳定
包含供应链风险高的元素
bulk/shear modulus 高但脆性或可加工性差
磁性指标好但 HHI 风险高
```

化工流程任务里，它会看流程是否只追求 purity，却带来：

```text
capital cost 太高
recycle ratio 过高
物料流强度不合理
流程结构过度复杂
存在不现实的小流股或循环
```

然后建议 Planner 加入 cost、material flow intensity、stability、risk 等目标。

## 9. Analyzer 和 Planner 的区别

最容易混淆的是 Analyzer 和 Planner。区别是：

```text
Analyzer：诊断问题
“top-100 分子里 40% 有 morpholine，可能代谢不稳定。”

Planner：把诊断变成下一轮目标
“加入 metabolic_stability objective，权重 0.2，方向 maximize。”

Implementer：把目标写成 scorer
“用 RDKit 检测 morpholine / labile groups，返回 penalty score。”

Optimizer：按新目标重新搜索
“生成下一批更符合目标的候选。”
```

所以 Analyzer 的本质是 **feedback generator**，Planner 是 **objective designer**，Implementer 是 **objective coder**。

## 10. 一句话总结

Analyzer 的具体作用是：**把 Optimizer 的输出从“分数列表”变成“科研诊断报告”**。它检查 top candidates 的共性、异常、失败模式和未被当前 objective 覆盖的约束，输出可操作建议，让 Planner 在下一轮新增或调整目标，从而避免固定目标优化中的 reward hacking。

[1]: https://github.com/btyu/SAGA "GitHub - btyu/SAGA · GitHub"
[2]: https://arxiv.org/html/2512.21782v2?utm_source=chatgpt.com "Accelerating Scientific Discovery with Autonomous Goal-evolving Agents"
[3]: https://arxiv.org/pdf/2512.21782?utm_source=chatgpt.com "Accelerating Scientific Discovery with Autonomous Goal-evolving Agents"


# Optimizer

Optimizer 是 SAGA 里的 **“候选方案搜索器”**。
Planner 决定“下一轮优化什么”，Implementer 把目标变成 scorer，Analyzer 负责诊断结果；而 **Optimizer 真正执行内层搜索**：在当前 objectives 固定的情况下，生成、筛选、迭代候选方案。

论文对 SAGA 的总体描述是：外层 LLM agents 负责分析优化结果、提出新目标、把目标转成可计算 scoring functions；内层则在当前目标下做 solution optimization。Optimizer 就是这个 **inner loop** 的主体。([arXiv][1])

## 1. Optimizer 的输入是什么

Optimizer 每一轮拿到的是 Implementer 已经整理好的目标函数集合，大概包括：

```text
objectives = [
  {name: antibacterial_activity, direction: maximize, weight: 0.4, scorer: ...},
  {name: toxicity, direction: minimize, weight: 0.2, scorer: ...},
  {name: novelty, direction: maximize, weight: 0.2, scorer: ...},
  {name: synthetic_accessibility, direction: maximize, weight: 0.2, scorer: ...}
]
```

还会拿到：

```text
initial population / seed candidates
candidate representation
domain-specific mutation or generation method
selection rule
diversity filter
budget, e.g. generations, population size, top-k
```

不同任务里的 candidate representation 不一样：

```text
抗生素：SMILES 分子
DNA：DNA sequence
nanobody：CDR 序列 / 蛋白结构候选
材料：化学式 + 晶体结构
化工流程：flowsheet / 单元操作连接图
```

## 2. Optimizer 的基本流程

可以把它看成一个“多目标进化搜索”循环：

```text
1. 初始化候选集合
2. 调用所有 scorer 给每个候选打分
3. 按权重聚合成综合 score，或做 Pareto / filter 选择
4. 选出高分且多样的候选作为 parents / elites
5. 用 LLM、遗传算法、diffusion model、RL 等方法生成新候选
6. 去重、合法性检查、多样性过滤
7. 重复若干代
8. 输出 top candidates 和完整分数表给 Analyzer
```

简化成伪代码就是：

```python
population = initialize_candidates()

for generation in range(num_generations):
    scores = evaluate(population, objectives)

    selected = select(
        population,
        scores,
        strategy="weighted_score + diversity"
    )

    offspring = generate_new_candidates(
        parents=selected,
        method=domain_specific_optimizer
    )

    offspring = filter_valid_and_diverse(offspring)

    population = survival_selection(
        old_population=population,
        offspring=offspring,
        scores=scores
    )

return top_k(population)
```

这里关键是：**Optimizer 不决定目标是否合理**。它只负责“在当前目标函数下尽量找高分候选”。目标是否缺失、是否被 reward hacking，是 Analyzer 下一步要判断的。

## 3. 分数怎么聚合

SAGA 的 Optimizer 通常面对的是多目标优化。每个 objective 有：

```text
score_i(candidate)
direction_i: maximize / minimize
weight_i
```

所以会先把不同目标的方向和尺度统一，再聚合成一个 composite score，例如：

```text
composite_score =
  w1 * normalized_activity
+ w2 * normalized_novelty
- w3 * normalized_toxicity
+ w4 * normalized_synthetic_accessibility
```

有些任务还会有 hard filter，例如：

```text
PAINS filter 必须通过
已知抗生素 motif 相似度不能太高
GC content 不能过端
结构预测置信度不能太低
energy above hull 不能太高
```

所以实际选择不是单纯“总分最高”，而是：

```text
先过合法性 / hard constraints
再看综合分
再保留多样性
```

## 4. 默认 Optimizer：LLM-based evolutionary algorithm

在抗生素和 DNA 这类序列/字符串任务中，SAGA 使用的核心思路是 **LLM-based evolutionary algorithm**。论文和项目页都把 SAGA 描述为一个双层系统：外层演化 objectives，内层优化候选方案；GitHub README 也强调 SAGA 不是假设固定目标，而是在双层过程中动态发现和优化 objectives。([GitHub][2])

LLM-based evolutionary optimizer 大致是：

```text
1. 选出当前高分候选作为 parents
2. 把 parents、目标描述、失败案例、评分反馈放进 prompt
3. 让 LLM 生成新的候选
4. 对新候选做格式和合法性检查
5. 调用 scorer 打分
6. 保留高分且多样的候选
```

例如小分子任务里，LLM 可能被要求基于高分 SMILES 做结构修改：

```text
Parent molecules:
- CCO...
- N1CCOCC1...

Current objectives:
- maximize antibacterial activity
- minimize toxicity
- maximize novelty
- improve metabolic stability

Generate new valid SMILES that improve these objectives.
```

然后 Optimizer 会验证这些 SMILES 是否有效，能否被 RDKit parse，是否重复，是否违反明显 filter。

## 5. 抗生素任务里的 Optimizer

抗生素设计里，Optimizer 的候选是 **SMILES 分子**。流程大致是：

```text
初始种群：来自 Enamine REAL Database
生成方式：LLM-based evolutionary algorithm
评估：调用 activity、toxicity、novelty、SA、QED、PAINS 等 scorer
选择：综合分 + 多样性
多样性处理：Butina clustering
输出：top molecules 给 Analyzer 和后续湿实验
```

这里 Optimizer 会努力生成“当前 objectives 下更高分”的分子。
但如果 objectives 漏掉了 metabolic stability，它就可能生成活性分高但含有不良结构的分子；这正是 Analyzer 后面要发现的问题。

## 6. DNA enhancer 任务里的 Optimizer

DNA 任务中，候选是固定长度 DNA sequence。Optimizer 的工作类似：

```text
初始种群：随机 DNA 序列
生成方式：LLM / evolutionary mutation
评估：MPRA 表达预测器、cell-type specificity、motif enrichment、GC penalty 等
选择：高 HepG2 specificity + 多样性
多样性：Hamming distance 过滤
输出：top regulatory sequences
```

在初始目标下，Optimizer 可能只会追求 HepG2 表达或 specificity；当 Analyzer 发现 motif 不够合理或 GC content 异常后，Planner 加新 objective，Optimizer 下一轮才会把这些新约束纳入搜索。

## 7. Nanobody 任务里的 Optimizer

Nanobody 任务更像传统蛋白工程里的遗传算法。候选主要是 CDR loop 序列，scaffold 固定或半固定。

论文相关材料描述的优化方式包括：

```text
候选：nanobody CDR loop 序列
父代选择：tournament selection
变异 / 重组：
  - CDR swap
  - single-point crossover
  - uniform crossover
  - random CDR mutation
评估：
  - Boltz2 / 结构预测
  - iPTM, pTM, PAE, pLDDT
  - CDR-epitope contacts
  - hydrogen bonds / salt bridges
  - developability
多样性：
  - CDR-only similarity 过滤
```

这个任务里 Optimizer 不只是“让 LLM 编序列”，而是更明确地采用遗传算法操作：选择、交叉、突变、保留精英。

## 8. 材料任务里的 Optimizer

材料设计里，Optimizer 更复杂，因为候选不是简单字符串，而是 **composition + crystal structure**。

大致流程是：

```text
1. 从 Materials Project 等数据库初始化候选
2. LLM 提出新的化学式或元素组合
3. diffusion model 生成 3D 晶体结构
4. universal ML force field 做结构优化
5. scorer 计算目标属性
6. 用 Pareto front 或多目标选择保留候选
```

在永磁材料里，目标可能包括：

```text
magnetic density
HHI supply risk
rare-earth / critical element penalty
stability
```

在超硬材料里，目标可能包括：

```text
bulk modulus
shear modulus
Vickers hardness
Pugh ratio
energy above hull
```

这里 Optimizer 的核心不是单个 LLM，而是 **LLM + 结构生成模型 + 物理/材料 property predictors** 的组合。

## 9. 化工流程任务里的 Optimizer

化工流程任务最特殊：Optimizer 不是进化算法，而是 **reinforcement learning agent**。

候选不是分子或序列，而是一个流程图：

```text
unit operations:
- distillation column
- decanter
- mixer
- splitter
- recycle stream

actions:
- 添加某个单元操作
- 设置操作参数
- 连接物料流
- 引入 recycle
- 终止流程生成
```

reward 来自当前 objectives，例如：

```text
product purity
capital cost
material flow intensity
recycle penalty
```

SAGA 外层每次改 objective 后，RL 的 reward 也会相应变化。也就是说，Optimizer 在化工任务中做的是：

```text
在当前 reward 下，从零训练或搜索一个更好的 separation flowsheet。
```

## 10. Optimizer 输出什么

Optimizer 输出给 Analyzer 的通常不是单个答案，而是一批候选和完整评估结果：

```text
top_candidates:
  candidate_id
  candidate representation
  per-objective scores
  composite score
  filter pass/fail
  diversity cluster
  generation history
```

Analyzer 需要这些信息来判断：

```text
top candidates 共同特征是什么？
是否有某些坏 motif 富集？
是否目标权重失衡？
是否 diversity collapse？
是否出现 reward hacking？
```

## 11. 和普通优化器的区别

普通科学 AI 优化器通常是：

```text
固定 objective → 优化 candidate → 输出 top candidate
```

SAGA 的 Optimizer 是：

```text
当前 objectives → 优化 candidate → 输出候选与证据
        ↑                              ↓
   Planner / Implementer ← Analyzer 诊断
```

所以 Optimizer 本身不一定是 SAGA 最创新的部分。SAGA 的创新点是：**Optimizer 被放进一个会自动修改目标函数的外层循环里**。Optimizer 负责把当前目标推到极致；Analyzer 负责发现“推到极致以后哪里不对”；Planner/Implementer 再修正目标。

一句话总结：**Optimizer 是 SAGA 的内层搜索引擎，它在当前 objectives 固定的条件下，用进化算法、LLM 生成、遗传算法、diffusion model 或 RL 等领域特定方法，生成并筛选高分候选；但目标本身是否合理，由外层 Analyzer–Planner–Implementer 循环不断修正。**

[1]: https://arxiv.org/abs/2512.21782?utm_source=chatgpt.com "Accelerating Scientific Discovery with Autonomous Goal-evolving Agents"
[2]: https://github.com/btyu/SAGA?utm_source=chatgpt.com "GitHub - btyu/SAGA"
