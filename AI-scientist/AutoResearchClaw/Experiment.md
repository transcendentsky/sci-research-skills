AutoResearchClaw 里的“实验部分”不是单独一个 stage，而是从 **Stage 9 到 Stage 15** 连成一条实验闭环：

```text
Stage 9  实验设计
Stage 10 代码生成
Stage 11 资源规划
Stage 12 实验运行
Stage 13 迭代修复 / 自愈
Stage 14 结果分析
Stage 15 决策：PROCEED / REFINE / PIVOT
```

也就是说，它的实验逻辑不是“生成一段代码跑一下”，而是 **假设 → 实验计划 → 可执行代码 → sandbox/docker/远程运行 → 自动诊断 → 修复 → 分析 → 决定是否重来**。

---

## 1. Stage 9：Experiment Design，先把假设变成实验计划

Stage 9 的输出是 `exp_plan.yaml`，它是后面所有实验代码生成和执行的锚点。DeepWiki 对 Phase D 的说明是：Stage 9–11 负责把 research hypotheses 转成 validated、hardware-aware 的 Python experiment code；Stage 9 本身是一个 gate stage，会生成结构化 YAML 实验计划。([DeepWiki][1])

这个 plan 里通常包括：

| 项                | 作用              |
| ---------------- | --------------- |
| objectives       | 这次实验要验证什么       |
| datasets         | 用什么数据集          |
| baselines        | 和哪些 baseline 比  |
| proposed methods | 新方法怎么实现         |
| ablations        | 去掉哪些组件做消融       |
| metrics          | 用什么指标判断好坏       |
| risk mitigation  | 如果数据、资源或结果失败怎么办 |

一个关键细节是：Stage 9 会做 **domain-aware design**。系统会检测研究领域，比如 ML、Physics、Bio 等，然后调整实验范式。比如 RL 题目如果时间预算很低，它会倾向于注入轻量约束，使用 `CartPole-v1` 这类 classic control，而不是 MuJoCo 这种重模拟环境，以保证在有限时间内能跑完。([DeepWiki][1])

另一个细节是 **plan normalization**：LLM 输出的 baselines、methods、datasets 可能是 list、dict 或 string，系统会把它们标准化成 list of dicts，至少包含 `name` 字段。这个设计是为了防止后面的代码生成阶段因为格式漂移崩掉。([DeepWiki][1])

---

## 2. BenchmarkAgent：自动选数据集、baseline 和评测协议

实验设计阶段还会用到 BenchmarkAgent。它不是简单让 LLM 拍脑袋选 dataset，而是一个四角色系统：

| Agent     | 做什么                                             |
| --------- | ----------------------------------------------- |
| Surveyor  | 搜索 HuggingFace Hub 和本地 benchmark knowledge base |
| Selector  | 根据 GPU 显存、时间预算、网络策略筛选候选                         |
| Acquirer  | 生成 data loading 代码和下载脚本                         |
| Validator | 用 `ast.parse()`、import 检查和 LLM review 检查坑点      |

它的目标是让实验尽量 grounded in standard metrics，而不是随便造一个数据集或指标。最终输出是一个 `BenchmarkPlan`，里面包含验证过的数据加载代码、依赖和 benchmark 方案。([DeepWiki][2])

这点很重要：AutoResearchClaw 的实验“可信度”主要靠这个环节和后面的结果校验来支撑。如果 benchmark 选错，后面代码再能跑也没有科研意义。

---

## 3. Stage 10：Code Generation，把实验计划变成代码

Stage 10 的主输出是 `experiment/main.py`，但新版不只是生成单文件代码。DeepWiki 说 Stage 10 会把 experiment plan 转成 executable Python code，并带有 hardware-aware generation、多层 validation 和可选的 CodeAgent orchestration。([DeepWiki][1])

核心机制是 **CodeAgent**。它有五个阶段：

| CodeAgent 阶段               | 作用                                   |
| -------------------------- | ------------------------------------ |
| Blueprint Planning         | 先生成实现蓝图，包括每个文件的伪代码、tensor shape、依赖顺序 |
| Sequential File Generation | 按依赖顺序一个文件一个文件生成                      |
| Execution-in-the-Loop      | 在 sandbox 中试跑，把错误反馈给 LLM 修           |
| Solution Tree Search       | 探索多个候选实现，选 sandbox 评估最好的             |
| Multi-Agent Review         | 最后进行 coder-reviewer 对话审查代码质量         |

输出是 `CodeAgentResult`，包含最终文件字典和 validation logs。([DeepWiki][2])

这意味着 Stage 10 不是“prompt 一下生成 main.py”，而是更像一个小型软件工程 pipeline：先架构设计，再逐文件实现，再运行验证，再修复，再 review。

---

## 4. Beast Mode / OpenCode：复杂实验会走更强的代码生成路径

AutoResearchClaw 还有一个 OpenCode “Beast Mode”。当任务被判断为复杂、多文件、需要更多工程组织时，可以路由到外部 OpenCode agent。Release note 里提到它会根据 6-signal complexity scoring 决定是否启用，并且可以 graceful fallback 到 CodeAgent。([GitHub][3])

这主要是为了避免复杂实验只生成一个脆弱的 `main.py`。比如多模型、多数据集、多脚本、多配置的实验，单文件代码容易崩，也不利于复现。

---

## 5. Stage 11：Resource Planning，估计资源和时间

Stage 11 输出 `resource_plan.json`。它会根据 Stage 9 的 `exp_plan.yaml` 和 Stage 10 生成的代码，估计 GPU 显存、CPU 核心数、运行时间等资源需求，并检查是否符合 `time_budget_sec`。([DeepWiki][1])

这里和 Stage 1 的硬件检测衔接起来：AutoResearchClaw 会检测 CUDA/MPS/CPU 和显存约束，然后让后面的代码生成、资源规划和执行路径尽量适配硬件。Phase D 文档明确提到 hardware-aware generation 会根据 `detect_hardware` 的 GPU 类型和 VRAM constraints 调整代码。([DeepWiki][1])

---

## 6. Stage 12：Experiment Run，真正跑实验

Stage 12 会执行 Stage 10 生成的实验代码。它不是固定一种运行方式，而是通过 `config.experiment.mode` 选择 backend。支持的模式包括：

| mode             | 用途                            |
| ---------------- | ----------------------------- |
| `simulated`      | 不真实执行，用 LLM/mock 跑通流程         |
| `sandbox`        | 本地 subprocess，适合轻量 CPU/GPU 实验 |
| `docker`         | 容器化运行，适合可复现的深度学习实验            |
| `ssh_remote`     | 远程服务器或集群，适合重 GPU 任务           |
| `colab_drive`    | Google Colab 异步执行             |
| `collider_agent` | 高能物理 / MadGraph5 一类模拟         |
| `biology_agent`  | 生物代谢建模 / COBRApy              |
| `stat_agent`     | 统计模拟实验                        |

这些模式由 factory 根据配置创建对应 sandbox backend。([DeepWiki][4])

Stage 12 的产物主要是 `runs/` 目录，里面保存 individual run logs 和 `results.json`。执行时由 `ExperimentRunner` 负责调度 sandbox、捕获 stdout/stderr、metrics 和 run 结果。([DeepWiki][4])

---

## 7. 执行不是只看 exit code，还会做运行时异常检测

AutoResearchClaw 的一个关键点是：**即使程序 exit code 是 0，也不代表实验成功。** Phase E 文档说它会对实验输出做多层 validation，检测运行失败、异常结果和质量问题。([DeepWiki][4])

Stage 13 的诊断会解析 stdout、stderr 和 `results.json`，识别几类问题：

| 问题类型                | 检测方式                       |
| ------------------- | -------------------------- |
| Code Crash          | traceback regex            |
| Dependency Error    | `ModuleNotFoundError`      |
| Resource Exhaustion | `CUDA out of memory`       |
| Metric Divergence   | NaN / Inf                  |
| Budget Timeout      | harness 的 `should_stop` 标记 |

这些问题会被转成 repair prompt，指导 LLM 做定向修复，而不是盲目重写全部代码。([DeepWiki][5])

---

## 8. Stage 13：Iterative Refine，自愈式实验修复

Stage 13 是实验部分最核心的“闭环”。它会：

```text
读取 Stage 12 baseline 结果
  ↓
诊断错误 / 低质量结果
  ↓
让 LLM 修改实验代码
  ↓
重新在 sandbox/docker 里跑
  ↓
比较 primary metric 是否改善
  ↓
保留最好版本或继续修
```

DeepWiki 把它描述成 hill-climbing optimizer：通过反复运行、分析 metrics、生成改进版本来提升代码质量和实验表现，直到收敛。([DeepWiki][5])

Stage 13 的输出包括：

| artifact              | 内容            |
| --------------------- | ------------- |
| `refinement_log.json` | 每一轮修复、运行结果和指标 |
| `experiment_final/`   | 最终保留的最佳代码版本   |
| evidence              | 给论文写作阶段用的实验依据 |

它在 simulated mode 里可以是 optional，但在 sandbox/docker 模式中通常会自动运行。([DeepWiki][5])

---

## 9. ExperimentHarness：防止 LLM 乱报 metric

实验运行里还有一个很重要的“信任边界”：`ExperimentHarness`。它会被注入执行环境，但 LLM 在 refinement 期间不能修改它。它负责标准化 metric 输出，比如 `report_metric(name, value)`，这样 parser 能稳定提取结果。它还会过滤 NaN/Inf，如果非有限值太多，就停止实验。([DeepWiki][5])

这个设计是为了防止一种常见问题：生成代码明明没有得到真实结果，却在 stdout 里随便打印漂亮数字。Harness 至少让 metric 输出格式、NaN 检查和停止条件有一个固定边界。

---

## 10. Stage 14：Result Analysis，多视角分析实验结果

Stage 14 会把 Stage 12 的 raw run logs 和 Stage 13 的 refinement 结果合并分析。输入包括：

| 输入                             | 来源       |
| ------------------------------ | -------- |
| `goal.md`                      | Stage 1  |
| `hypotheses.md`                | Stage 8  |
| `stage-12/runs/*.json`         | 初始实验运行   |
| `stage-13/refinement_log.json` | 修复后的实验结果 |

它会识别 `config.experiment.metric_key` 指定的 primary metric，比较 raw runs 和 refined version；如果 refined version 更好，或者原始数据不足，就用 refinement data 重建 `metrics_summary`。([DeepWiki][6])

分析时会用三个角色：

| 角色            | 关注点                                        |
| ------------- | ------------------------------------------ |
| optimist      | 强调正面结果和优势                                  |
| skeptic       | 检查 claim、validity、statistical significance |
| methodologist | 检查实验 protocol、可复现性和技术严谨性                   |

这一步不是简单总结结果，而是把实验结果放回 hypothesis 里判断：结果是否支持假设？有没有统计意义？protocol 是否可信？([DeepWiki][6])

---

## 11. Stage 15：Research Decision，决定继续、修、还是转向

Stage 15 会基于 Stage 14 的分析做三种决策：

| 决策        | 含义                    |
| --------- | --------------------- |
| `PROCEED` | 实验足够支撑论文，进入写作阶段       |
| `REFINE`  | 回到 Stage 13，继续修代码或补实验 |
| `PIVOT`   | 回到更早的研究/假设阶段，换方向      |

DeepWiki 说明 Phase F 的 decision 可以 loop back：`PIVOT` 回 Stage 8，`REFINE` 回 Stage 13，`PROCEED` 才进入 Stage 16 写论文。([DeepWiki][6])

所以实验失败在这里不是终点，而是信号。如果只是代码问题或结果不够好，走 REFINE；如果假设本身站不住，走 PIVOT；如果证据足够，才进入论文写作。

---

## 12. Docker 和网络策略：控制依赖、隔离和复现性

Release note 里提到 Docker sandbox 有几项实验相关增强：

| 功能                         | 意义                                           |
| -------------------------- | -------------------------------------------- |
| network policy             | 控制网络访问：`none`、`setup_only`、`pip_only`、`full` |
| dynamic dependency install | 根据 `requirements.txt` 动态装依赖                  |
| pre-cached datasets        | CIFAR-10/100、MNIST、FashionMNIST、STL-10、SVHN  |
| extended ML stack          | torch、torchvision、timm、einops、transformers 等 |

这些设计服务于两个目标：一是减少依赖缺失导致的失败，二是提高实验可复现性和安全隔离。([GitHub][3])

---

## 13. 图表生成也是实验链路的一部分

虽然 FigureAgent 更靠近论文写作，但它依赖实验结果。Release note 里说 FigureAgent 是 5-sub-agent 流程：Planner → CodeGen → Renderer → Critic → Integrator，并支持 academic-quality chart、300 DPI、colorblind-safe palette、内置 chart templates 和 LLM fallback。([GitHub][3])

也就是说实验输出不仅会变成 metrics summary，还会进一步生成论文图表，比如 ablation chart、heatmap、comparison bar plot 等。

---

## 14. 总结：实验部分的本质是一个“可执行科研闭环”

可以用下面这张表概括：

| 阶段       | 输入                     | 输出                                         | 关键机制                                               |
| -------- | ---------------------- | ------------------------------------------ | -------------------------------------------------- |
| Stage 9  | hypotheses、synthesis   | `exp_plan.yaml`                            | domain-aware plan、baseline/dataset/metric/ablation |
| Stage 10 | `exp_plan.yaml`        | `experiment/main.py` 或多文件代码                | CodeAgent、Beast Mode、validation                    |
| Stage 11 | plan + code + hardware | `resource_plan.json`                       | 时间、显存、CPU 预算                                       |
| Stage 12 | code + backend config  | `runs/`, `results.json`                    | sandbox/docker/ssh/colab/domain agent              |
| Stage 13 | run logs + errors      | `refinement_log.json`, `experiment_final/` | self-healing、hill-climbing、runtime diagnosis       |
| Stage 14 | raw + refined results  | analysis report                            | optimist/skeptic/methodologist debate              |
| Stage 15 | analysis               | PROCEED / REFINE / PIVOT                   | 决定写论文、继续修、还是换假设                                    |

一句话说：**AutoResearchClaw 的实验部分是“自动实验设计 + 自动代码工程 + 多环境执行 + 自愈修复 + 结果审查 + 决策回路”的组合，而不是单次代码运行。**

[1]: https://deepwiki.com/aiming-lab/AutoResearchClaw/3.3-phase-d%3A-experiment-design "Phase D: Experiment Design | aiming-lab/AutoResearchClaw | DeepWiki"
[2]: https://deepwiki.com/aiming-lab/AutoResearchClaw/7-multi-agent-subsystems "Multi-Agent Subsystems | aiming-lab/AutoResearchClaw | DeepWiki"
[3]: https://github.com/aiming-lab/AutoResearchClaw/releases "Releases · aiming-lab/AutoResearchClaw · GitHub"
[4]: https://deepwiki.com/aiming-lab/AutoResearchClaw/3.4-phase-e%3A-experiment-execution "Phase E: Experiment Execution | aiming-lab/AutoResearchClaw | DeepWiki"
[5]: https://deepwiki.com/aiming-lab/AutoResearchClaw/4.3-iterative-refinement-loop "Iterative Refinement Loop | aiming-lab/AutoResearchClaw | DeepWiki"
[6]: https://deepwiki.com/aiming-lab/AutoResearchClaw/3.5-phase-f%3A-analysis-and-decision "Phase F: Analysis and Decision | aiming-lab/AutoResearchClaw | DeepWiki"
