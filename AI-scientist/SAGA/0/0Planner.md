在 SAGA (Scientific Autonomous Goal-evolving Agent) 框架中，**规划器 (Planner)** 是整个“外环”系统的核心大脑，负责将模糊的科学目标转化为具体的可计算目标。

以下是规划器的具体步骤和细节：

### 1. 输入处理与上下文感知
规划器首先接收并分析来自三个渠道的信息，以确定当前的研究状态：
*   **高层目标 (High-level Goal)：** 用户提供的自然语言指令（例如：“设计新型、高效、安全且可合成的抗生素”）。 [Framework Overview](https://alphaxiv.org/abs/2512.21782v2?page=17)
*   **上下文信息 (Context Information)：** 包括任务背景、特定约束、已知的科学原理或用户对特定目标类型的偏好。 [Input Details](https://alphaxiv.org/abs/2512.21782v2?page=35)
*   **分析报告 (Analysis Report)：** 从第二轮迭代开始，规划器会读取**分析器 (Analyzer)** 生成的报告，了解当前候选方案的优缺点、目标之间的冲突以及改进建议。 [Planner Logic](https://alphaxiv.org/abs/2512.21782v2?page=36)

### 2. 目标分解与公式化 (Gap Analysis)
基于上述输入，规划器利用 LLM 的推理能力执行以下逻辑步骤：
*   **差异识别：** 识别当前状态（由分析器提供）与最终科学目标之间的差距。
*   **任务分解：** 将复杂的宏观目标分解为多个**可计算、可测量**的具体优化目标。 [Planner Tasks](https://alphaxiv.org/abs/2512.21782v2?page=18)
*   **制定细节：** 为每个分解出的目标定义关键属性，包括：
    *   **名称与描述：** 明确该目标代表什么（如“Vickers 硬度”或“PD-L1 结合亲和力”）。
    *   **优化方向：** 确定是最大化、最小化还是作为二元过滤条件。
    *   **相对权重：** 定义多目标优化中的重要程度。 [Objective Specs](https://alphaxiv.org/abs/2512.21782v2?page=36)

### 3. 规划-执行重试循环 (Retry Loop)
规划器并非独立运行，它与**执行器 (Implementer)** 存在紧密的反馈机制：
*   如果执行器发现某个目标在现有工具库中无法实现，且通过网络搜索和编程也无法构建可靠的评分函数，它会通知规划器。
*   规划器随后必须**修正其提议**，寻找替代的可计算指标或简化目标，直到所有目标都有对应的评分函数。 [Retry Mechanism](https://alphaxiv.org/abs/2512.21782v2?page=37)

### 4. 动态权重调整与策略演进
随着实验的进行，规划器会根据进度动态调整策略：
*   **权重平衡：** 如果分析器指出某项指标已达标但另一项陷入停滞，规划器会调低已达标指标的权重，调高薄弱指标的权重。 [Weight Adjustment](https://alphaxiv.org/abs/2512.21782v2?page=14)
*   **引入新约束：** 随着对设计空间的深入了解，规划器可能会引入初期未考虑的约束（如代谢稳定性或合成复杂度）。

---

### 规划器在不同模式下的操作细节

| 模式 | 规划器的具体细节 |
| :--- | :--- |
| **Co-pilot (副驾驶)** | 规划器生成目标提议，由人类科学家审查、编辑或直接批准。 [Co-pilot Mode](https://alphaxiv.org/abs/2512.21782v2?page=18) |
| **Semi-pilot (半自动)** | 人类只在分析阶段提供反馈，规划器根据人类对结果的评价自主决定下一步的目标。 [Semi-pilot Mode](https://alphaxiv.org/abs/2512.21782v2?page=18) |
| **Autopilot (全自动)** | 规划器完全独立工作，根据分析器自动生成的报告自主演进目标。 [Autopilot Mode](https://alphaxiv.org/abs/2512.21782v2?page=19) |

> "Planner systematically decomposes the high-level scientific goal into concrete, computationally tractable objectives at each iteration." [Planner Definition](https://alphaxiv.org/abs/2512.21782v2?page=36)