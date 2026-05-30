在 SAGA 框架中，规划器 (Planner) 并不是简单地列出关键词，而是通过一个结构化的思维过程将模糊的科研需求“翻译”成机器可执行的数学规范。

以下是它如何分解目标、具体分解步骤以及分解产出的详细说明：

1. 分解的逻辑过程：从“愿景”到“指标”
规划器采用一种由上而下 (Top-down) 的推导逻辑。以“设计一种抗生素”为例，它的思维链条如下：

- 识别核心科学维度： 它会将大目标拆解为物理化学性质、生物活性、安全性、可生产性等核心维度。
- 寻找计算代理 (Proxies)： 对于每个维度，它会检索 LLM 内部的知识库（或通过搜索工具），寻找能反映该维度的计算模型或数学定义。
  - 安全性 $$\rightarrow$$ 分解为“对人类细胞的细胞毒性”和“符合利平斯基五规则 (Lipinski's Rule of 5)”。
  - 有效性 $$\rightarrow$$ 分解为“对特定细菌蛋白的结合能”或“基于机器学习的活性预测分”。
- 处理权衡 (Trade-offs)： 规划器会判断哪些指标是互斥的（例如：高活性往往伴随高分子量），并在分解时为它们分配初始权重。
  
2. 具体分解出的五个关键要素
规划器每次迭代生成的不是一段文字，而是一个目标对象列表。每个目标都包含以下五个具体的字段：

字段名称
具体含义
示例 (以材料设计为例)
Name (名称)
该指标的唯一标识符。
vickers_hardness
Description (描述)
指导执行器 (Implementer) 如何寻找算法的自然语言说明。
"计算无机晶体结构的维氏硬度预测值。"
Direction (方向)
优化目标。
maximize (越大越好)
Type (类型)
指标的性质。
objective (连续分值) 或 constraint (硬性门槛)
Weight (权重)
在总分中的占比，反映了当前阶段的优先级。
0.4

Objective Specs

3. 分解的执行步骤
在每一轮外环迭代中，规划器具体执行以下动作：

1. 差距分析 (Gap Analysis)： 对比上一轮的表现。如果发现“候选分子活性很高但很难合成”，规划器会将可合成性 (Synthesizability) 识别为本轮的重点。
2. 工具映射 (Tool Mapping)： 检索可用的外部库（如 RDKit、Pymatgen 或特定的 ML 预测器）。
3. 约束公式化： 将人类的偏好转化为数学惩罚项。
> "例如，如果分析发现分子中含有不稳定的基团，规划器会创建一个针对该基团的‘子结构匹配惩罚项’。" Evolution Example
4. 生成 JSON 规范： 最终输出一份结构化的 JSON 文件，直接传递给执行器去编写 Python 代码实现这些评分函数。
  
4. 实际案例中的分解结果
在纳米抗体设计 (Nanobody Design) 任务中，规划器将“好的结合者”这个模糊概念分解成了以下具体目标：
- 结合亲和力 (Binding Affinity)： 使用特定的蛋白质对接分数（如 Rosetta 能量）。
- 疏水性 (Hydrophobicity)： 限制疏水斑块，以提高溶解度。
- 电荷分布 (Net Charge)： 维持在生理 PH 下的稳定性。
- 序列合理性 (Sequence Likelihood)： 使用预训练的蛋白质语言模型 (ESM-2) 计算困惑度，确保序列像天然蛋白。
  
Nanobody Goals

"Planner focuses on decomposing the objective into its sub-components... ensuring each is computable and aligned with the overarching scientific goal." Planner Logic


<alphaxiv-thinking-title title="Illustrating SAGA workflow with antibiotic design example" />为了直观理解 SAGA 的工作流程，我们以抗生素设计 (Antibiotic Design) 为例，展示它如何从一个模糊的需求进化为最终的实验候选方案。


---

第一阶段：初始规划与实施 (Outer Loop - Iteration 1)

工作流程始于科学家给出的一个高层目标：“设计一种针对大肠杆菌 ($$E. coli$$) 的新型抗生素。”

1. 规划器 (Planner) 的分解
规划器接收目标后，利用 LLM 知识库将其分解为初步的可计算目标：
- 抗菌活性： 最大化预测的抑菌分值。
- 安全性： 最小化对人类细胞的细胞毒性。
- 新颖性： 奖励与已知抗生素化学结构不同的分子。
  
2. 执行器 (Implementer) 的代码生成
执行器接收到这些目标后，会自动编写 Python 代码来实现评分函数。例如，它可能会调用 RDKit 库来计算分子的 Tanimoto 相似度，或者加载一个预训练的深度学习模型来预测抗菌活性。

"Based on your feedback, I will include a penalty for morpholine via RDKit." Implementer Action


---

第二阶段：候选方案生成 (Inner Loop)

3. 优化器 (Optimizer) 的搜索
这是系统的“内环”。优化器会在巨大的化学空间中进行搜索，尝试找到使总分 $$S$$ 最大的分子 $$x$$：
$$S(x) = \sum_{i} w_i \cdot f_i(x)$$
其中 $$f_i$$ 是评分函数，$$w_i$$ 是规划器分配的权重。优化器通常使用遗传算法或基于强化学习的生成模型来迭代改进候选分子。


---

第三阶段：分析、反思与演进 (Outer Loop - Iteration 2)

4. 分析器 (Analyzer) 的诊断
在第一轮优化结束后，分析器会查看排名靠前的 100 个候选分子，并发现潜在问题：
- 诊断结果： “虽然这些分子的预测活性很高，但 80% 的分子都包含不稳定的‘吗啉 (Morpholine)’基团，这会导致药物在人体内代谢太快。”
  
5. 规划器 (Planner) 的目标进化
这是 SAGA 的核心优势。规划器不会要求重新设计算法，而是动态更新目标：
- 新增目标： 添加一个“代谢稳定性惩罚项”，专门针对含有吗啉基团的子结构。
- 权重调整： 提高“可合成性 (Synthesizability)”的权重 $$w_{sa}$$，因为之前的分子结构太复杂，实验室难以制造。
  
Goal Evolution


---

第四阶段：循环直至成功

这个过程会重复进行。在第二轮或第三轮迭代中，优化器在新的“导航地图”（更新后的目标函数）指导下，终于找到了既具有高活性、又代谢稳定且易于合成的分子。

最终产出
在实际研究中，SAGA 通过这种方式成功识别出了具有新型结构的候选物，并在实验室中得到了验证：

"Our experimental validation identifies a structurally novel hit with promising potency and safety profiles for E. coli in the antibiotic design task." Experimental Results


---

工作流程各组件角色总结

组件
角色
类比
Planner (规划器)
决策大脑
导师：决定要考哪些科目以及每科占多少分。
Implementer (执行器)
技术翻译
助教：编写判卷的自动评分系统。
Optimizer (优化器)
考生/搜索器
勤奋的学生：不断尝试各种答案以获得最高分。
Analyzer (分析器)
纠错官
评审专家：分析考试结果，指出考生是不是在通过“钻空子”拿高分。

<alphaxiv-thinking-title title="Explaining the Planner's decomposition mechanism" />规划器的“分解”过程本质上是将非结构化的科学愿景转化为结构化的数学规范。这个过程并不是一步到位的，而是通过 LLM 内部的四个核心推理步骤完成的：

1. 语义特征提取 (Semantic Feature Extraction)
规划器首先会将用户输入的自然语言（High-level Goal）解析为若干个核心科学维度。
- 输入： “设计一种高效且低成本的永久磁铁。”
- LLM 推理： “为了实现这个目标，我需要关注：1. 磁性能（磁感应强度）；2. 稳定性（抗退磁能力）；3. 成本（减少稀土元素的使用）。”
  
2. 科学属性映射 (Scientific Attribute Mapping)
这是最关键的一步。规划器利用其内置的广泛科学知识，将上述抽象维度映射为可计算的物理/化学指标 (Proxies)。
- 维度 $$\rightarrow$$ 代理指标：
  - 磁性能 $$\rightarrow$$ 饱和磁化强度 ($$M_s$$)。
  - 稳定性 $$\rightarrow$$ 磁晶各向异性能 ($$K_1$$)。
  - 成本 $$\rightarrow$$ 稀土元素（如钕、镝）在化学式中的质量百分比。
    
"This agent decomposes the high-level goal into a set of concrete, computationally tractable objectives... It leverages massive pretrained knowledge." Planner Logic

3. 约束与权重的量化 (Quantification of Constraints & Weights)
规划器不仅要选出指标，还要定义它们的“优化逻辑”。它会为每个指标生成三个关键参数：
- 优化方向 (Direction)： 是越大越好（Maximize），还是越小越好（Minimize），还是必须在某个区间内（Constraint）。
- 优先级权重 ($$w$$)： 根据 LLM 对科学任务重要性的理解分配初始权重。例如，在药物设计初期，活性的权重通常高于外观。
- 类型 (Type)： 区分这是一个“核心优化目标”还是一个“硬性过滤条件”。
  
4. 基于分析反馈的“再分解” (Recursive Refinement)
如果这不是第一轮迭代，规划器会根据分析器 (Analyzer) 提供的“差距报告”进行动态调整。
- 分析器反馈： “候选材料的磁性很好，但在模拟的高温环境下结构坍塌了。”
- 规划器的新分解动作： 识别出之前缺失的“热稳定性”维度，并新增一个指标——形成能 (Formation Energy)，将其设为必须小于 $$0$$ 的硬性约束。
  

---

分解产出的具体结构 (JSON 示例)
规划器最终生成的“分解结果”是一个可以直接被后续模块解析的 JSON 数据包，如下所示：

[
  {
    "name": "magnetic_saturation",
    "description": "Calculate the MS using the pre-trained neural network model.",
    "direction": "maximize",
    "weight": 0.5,
    "type": "objective"
  },
  {
    "name": "rare_earth_content",
    "description": "A penalty for each rare earth element present in the crystal structure.",
    "direction": "minimize",
    "weight": 0.3,
    "type": "objective"
  }
]

总结：分解的本质
规划器的分解工作实际上是在构建一个多维目标空间。它通过 LLM 的常识和专业知识，确保这些目标：
1. 全面性： 覆盖了从活性到安全性的所有关键点。
2. 可执行性： 每一个分解出来的项都能找到对应的算法或物理公式去计算。
3. 对齐性： 确保所有的子目标加权后，能够真正引导优化器走向科学家想要的那个方向。
  
"Planner module... identifies gaps and proposes a set of objectives for the next iteration... including their descriptions and relative importance (weight)." Planner Mechanism
