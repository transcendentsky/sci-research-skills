以下是 **Galaxy‑Dawn/claude‑scholar** 仓库中 **Ideation（研究构思 / Research Ideation）部分的具体细节**（也就是 research‑ideation 工作流/技能的核心内容与结构），总结自官方 README、技能定义、参考文件（5W1H 框架、gap 分析等）以及相关资料：([GitHub][1])

---

## 📌 1) Ideation 在 Claude‑Scholar 中的位置

在 Claude Scholar 的 **核心研究工作流（Core Workflow）** 中，**Research Ideation** 是整个学术科研生命周期的第一阶段，负责：

* 把 **模糊的研究主题/兴趣** 转换成 **结构化研究问题**
* 发现研究空白（Gaps）
* 形成 **初步研究计划** 与 **行动路线图**
  这一阶段通常由 `research‑ideation` 技能（skill）与配套 agent（如 `literature‑reviewer`）驱动，并通过命令 `/research‑init` 等触发。([GitHub][2])

---

## 📌 2) 核心目标

**Research Ideation 的目标是：**

✔ 系统梳理你提出的研究主题
✔ 识别现有文献与方法的不足
✔ 提出清晰的研究问题、假设与方向
✔ 形成可落地的研究计划与下一步行动建议

核心输出通常包括：

* 文献综述摘要（structured literature review）
* 研究空白与机会分析（gap analysis）
* 明确的研究问题（research questions）
* 初步方法选择
* 研究计划与时间表草案（plan/proposal）([LobeHub][3])

---

## 🧠 3) 核心构成模块与逻辑

### ✅ 3‑a）系统思考：5W1H 框架

这是 Ideation 阶段的核心结构化思维工具，用来全面审视研究主题，从多个角度构造问题：([GitHub][4])

| 维度        | 关键问题            |
| --------- | --------------- |
| **What**  | 研究什么？核心对象、现象或问题 |
| **Why**   | 为什么重要？学术与实际意义   |
| **Who**   | 谁关心？利益相关者与目标群体  |
| **When**  | 何时研究？研究时间范围与时机  |
| **Where** | 在哪些情境/应用领域      |
| **How**   | 如何做？初步方法 & 技术路线 |

这一框架帮助从模糊兴趣到结构化问题逐步推进。([GitHub][4])

---

### ✅ 3‑b）文献综述与收集

research‑ideation 能协助自动化 **文献检索与筛选**：

* 构建有效的学术搜索关键词并执行检索
* 根据质量或主题评估论文
* 通过 Zotero MCP 自动导入 DOI、挂载 open‑access PDF
* 组织主题性文献集合（如：核心论文、方法类、基线等）([LobeHub][3])

输出的文献总结可以为后续 gap 分析、问题设定提供依据。

---

### ✅ 3‑c）Gap 分析（研究空白）

**系统识别研究机会**，常用的分析类别包括：([LobeHub][3])

* **文献 Gap**：主题未覆盖或观点矛盾
* **方法 Gap**：现有方法不足或不适用
* **应用 Gap**：理论未落地实际场景
* **跨学科 Gap**：不同领域交叉潜力
* **时间 Gap**：老问题随时间变化的新动态

Gap 分析不只是列缺点，也是评估领域成熟度与机会。

---

## 📑 4) 输出成果与产物

在 Ideation 阶段，常见的输出包括：([LobeHub][3])

### 🧾 文献综述草稿

结构化 Markdown 格式综述，包括趋势、争议点与代表性论文。

### 🎯 明确的研究问题及假设

基于 gap 识别设定具有可行性、可度量、可推进的研究问题（可参考 SMART 原则）。

### 🧪 初步方法选择

对比可选方法（理论、实验、系统构建、数据分析等），列出优缺点与资源需求。

### 📅 研究计划（Plan / Proposal）

时间线、阶段性里程碑、资源评估、潜在风险与解决策略。

示例模板结构可能是：

```
- 主题与背景
- 核心研究问题
- 文献趋势与空白
- 方法选择与理由
- 实验设计概览
- 时间线与资源安排
- 预期贡献
```

([LobeHub][3])

仓库还提供了示例，如 `examples/example‑research‑proposal.md` 展示如何把 Ideation 结果具体成一个可执行的提案。([GitHub][5])

---

## ⚙️ 5) 典型交互与命令

主要触发机制：

* **`/research‑init [topic]`**
  从用户的研究兴趣或关键词开始，逐步推进到文献回顾、问题设定与初步计划。([GitHub][2])

* **Zotero 相关命令**
  如 `/zotero‑review`, `/zotero‑notes` 等辅助文献整理与笔记生成，这些常配合 ideation 使用。([GitHub][2])

---

## 🧩 6) 总体工作流串联

Ideation 是 Claude Scholar 整体研究生命周期的“启动部分”，其结果往往会：

👉 支撑后续的实验设计与执行
👉 作为论文写作与综述部分草稿的基础
👉 通过 Obsidian 等工具存入项目知识库用于长期管理 ([GitHub][1])

---

如果你想，我也可以帮你生成 **research‑ideation 示例 Prompt / 交互模板**，用 Claude Scholar 实际执行一次完整的 ideation 流程。需要的话告诉我你的研究主题！

[1]: https://github.com/Galaxy-Dawn/claude-scholar?utm_source=chatgpt.com "GitHub - Galaxy-Dawn/claude-scholar: Semi-automated research assistant for academic research and software development. Supports Claude Code, OpenCode, and Codex CLI across ideation, coding, experiments, writing, and publication. · GitHub"
[2]: https://github.com/Galaxy-Dawn/claude-scholar/blob/main/CLAUDE.md?utm_source=chatgpt.com "claude-scholar/CLAUDE.md at main · Galaxy-Dawn/claude-scholar · GitHub"
[3]: https://lobehub.com/skills/galaxy-dawn-claude-scholar-research-ideation?utm_source=chatgpt.com "Research Ideation | Skills Marketplace · LobeHub"
[4]: https://github.com/Galaxy-Dawn/claude-scholar/blob/main/skills/research-ideation/references/5w1h-framework.md?utm_source=chatgpt.com "claude-scholar/skills/research-ideation/references/5w1h ... - GitHub"
[5]: https://github.com/Galaxy-Dawn/claude-scholar/blob/main/skills/research-ideation/examples/example-research-proposal.md?utm_source=chatgpt.com "claude-scholar/skills/research-ideation/examples/example ... - GitHub"
