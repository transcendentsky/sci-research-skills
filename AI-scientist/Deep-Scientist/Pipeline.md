下面按**“用户怎么用”**和**“代码内部怎么跑”**两层来拆 DeepScientist 的整体流程。

## 一句话概括

DeepScientist 不是一个“输入论文 → 一次性生成结果”的脚本，而是一个**本地优先的长期研究工作台**：每个研究任务叫一个 **quest**，每个 quest 都是一个独立 Git 仓库；系统把论文、baseline、实验、分支、日志、记忆、报告和写作产物都沉淀在这个仓库里，然后通过 Web/TUI/连接器持续推进。README 也明确强调它支持“one repo per quest”“visible research progress”“human takeover anytime”，并内置 Codex、Claude Code、Kimi Code、OpenCode 等 runner。([GitHub][1])

---

## 1. 最外层启动流程：npm 只是入口，Python 才是核心 runtime

整体启动链大概是：

```text
npm install -g @researai/deepscientist
        ↓
ds / ds --here
        ↓
bin/ds.js 启动器准备本地 Python/uv runtime
        ↓
Python daemon 启动
        ↓
Web UI / TUI / connectors 都连到同一个 daemon
```

官方架构文档写得很直白：`ds` 是普通用户的启动路径，它负责准备 runtime、启动 daemon，并暴露共享的 Web/TUI API；关键设计是 **JavaScript 是 launcher，Python 是 runtime authority**。也就是说，npm 包主要解决安装和启动体验，真正的产品行为在 Python 服务、prompts 和 skills 里。([GitHub][2])

默认本地工作目录是：

```text
~/DeepScientist/
  runtime/   # Python/uv runtime、工具
  config/    # 配置、baseline registry
  memory/    # 全局记忆卡片
  quests/    # 每个研究任务一个 Git 仓库
  logs/      # daemon 和 runtime 日志
  cache/     # 缓存
```

这些目录说明了它的核心理念：不是把状态藏在一次聊天上下文里，而是把研究过程落到文件、Git、日志、artifact 和 memory 上。([GitHub][2])

---

## 2. 用户侧主流程：从 Start Research 到一个持久化 quest

用户进入 Web 工作区后，主要有两个入口：`Start Research` 和 `Open Project`。`Start Research` 用来创建新 quest，`Open Project` 用来继续已有 quest。官方 guided workflow 说明：主页不是聊天框，而是研究工作区的启动面板。([GitHub][3])

`Start Research` 本质上不是简单的新建项目表单，它会同时做四件事：

```text
收集结构化研究上下文
        ↓
编译成 kickoff prompt
        ↓
可选绑定 reusable baseline
        ↓
持久化 startup_contract，供后续 prompt 构建使用
```

这个 startup contract 会包含研究目标、baseline 链接、论文/参考资料、runtime 约束、目标列表、是否需要论文、研究强度、决策模式、启动模式、Git 策略等信息。文档里明确列出了前端表单模型、派生字段和提交给后端的 payload。([GitHub][4])

创建后，一个 quest 会落在：

```text
~/DeepScientist/quests/<quest_id>/
```

并且它本身就是一个 Git 仓库。里面会有 `quest.yaml`、`brief.md`、`plan.md`、`status.md`、`SUMMARY.md`、`.ds/events.jsonl`、`.ds/user_message_queue.json`、`.ds/interaction_journal.jsonl` 等状态文件。官方架构文档强调：这就是 DeepScientist 能像“持久研究地图”而不是一次性聊天那样工作的原因。([GitHub][2])

---

## 3. 单次消息/单轮执行流程：daemon 调度，prompt/skill 驱动，runner 执行

当用户在 Web、TUI 或连接器里发一条普通消息时，流程大概是：

```text
用户消息进入 Web/TUI/connector
        ↓
daemon 写入 quest history
        ↓
如果 quest 空闲：立即 schedule 一个 turn
如果 quest 正在跑：进入队列，稍后通过 artifact.interact(...) 交给 agent
        ↓
daemon 选择 runner
        ↓
daemon 选择当前 skill
        ↓
PromptBuilder 组装本轮 prompt
        ↓
runner 启动 agent
        ↓
agent 通过 MCP 工具操作 memory / artifact / bash_exec
        ↓
结果写回文件、artifact、Git、日志、memory
        ↓
UI/Canvas/Details 从这些持久状态重建
```

Runtime 文档把实际 turn lifecycle 列成：`submit_user_message(...)` → `schedule_turn(...)` → worker 进入 `_drain_turns(...)` → `_run_quest_turn(...)` → choose runner → choose skill → build prompt → start runner → agent 使用 MCP、文件、Git 和 shell → runner 退出并记录输出。([GitHub][5])

这里很关键的一点是：DeepScientist 当前并不是一个“中央状态机严格推进每一步”的重型 workflow engine。官方文档明确说它是 **prompt-led、skill-led、file-led quest runtime**：daemon 负责队列、执行、API、连接器和恢复；研究纪律主要由 prompt 和 skill 文件定义；持久状态在 quest 文件、memory、artifact、Git、run log 里。([GitHub][5])

---

## 4. 研究阶段流程：scout → baseline → idea → experiment → analysis → write → finalize

从研究逻辑上看，它内置了一套“研究阶段锚点”：

```text
scout
  ↓
baseline
  ↓
idea
  ↓
experiment
  ↓
analysis-campaign
  ↓
write
  ↓
finalize
```

另外还有一个 `decision` 技能，它不是普通阶段，而是跨阶段使用：当需要判断继续、分支、停止、重置、等待用户决策时调用。文档也强调这个图不是线性的，可以回退，例如 `write -> experiment`、`experiment -> idea`、`analysis-campaign -> experiment`。([GitHub][5])

每个阶段的职责大致是：

| 阶段                  | 主要任务                         |
| ------------------- | ---------------------------- |
| `scout`             | 明确任务框架、查找 baseline、澄清指标和数据集  |
| `baseline`          | 导入、复现、修复、验证可信 baseline       |
| `idea`              | 在 baseline 清楚后生成、比较、选择研究方向   |
| `experiment`        | 对选定 idea 做主实验实现和评估           |
| `analysis-campaign` | 做消融、鲁棒性、切片实验、审稿补充实验          |
| `write`             | 把证据转成大纲、草稿、论文 bundle         |
| `finalize`          | 汇总 claim、状态、结论和关闭检查          |
| `decision`          | 做 go/stop/branch/reuse 等路线决策 |

这些不是我推断的；Prompt/Skills/MCP guide 里列了标准 stage skills、使用场景、主要职责和典型移交流程。([GitHub][6])

但要注意一个实现细节：新 quest 当前通常从 `active_anchor: baseline` 开始，daemon 并不会强制自动把所有任务从一个 stage 推到下一个 stage。它更多依赖 prompt、skill、artifact 和 durable files 来维持纪律；因此它更像“带强约束和可审计状态的研究 copilot runtime”，还不是一个完全自动化的中央 stage controller。([GitHub][5])

---

## 5. Prompt 构建流程：不是一个大 prompt，而是每轮动态组装

每一轮执行前，`PromptBuilder` 会把很多来源合成当前 turn 的 prompt，包括：

```text
system.md
shared interaction contract
runtime context
active communication surface
connector-specific rules
当前用户要求
quest context
recent durable state
research delivery policy
paper/evidence snapshot
retry / resume 信息
priority memory
recent conversation
attachments
current user message
```

官方文档明确说 DeepScientist “does not run from one static mega-prompt”，而是每一轮从 core system prompt、runtime state、quest files、startup contract、selected memory、connector rules 和 active skill structure 重新构建。([GitHub][6])

这一步回答三个问题：

```text
这个 quest 现在要做什么？
已经有哪些持久状态？
当前 surface / stage 应该遵守什么行为规则？
```

所以它不是只靠聊天历史，而是把 `brief.md`、`plan.md`、`status.md`、`SUMMARY.md` 这些 quest 文件作为 prompt 的一等事实来源。([GitHub][6])

---

## 6. MCP 工具分层：memory 记住，artifact 记录/决策，bash_exec 执行

DeepScientist 内置 MCP surface 很克制，只有三个 namespace：

```text
memory
artifact
bash_exec
```

文档给出的心智模型是：

```text
memory   = remember
artifact = decide and record
bash_exec = run and monitor
```

`memory` 用来写入、读取、搜索、提升全局记忆；适合保存复现实验教训、论文笔记、稳定 caveat、失败经验。`artifact` 是 quest 控制面，负责 durable research state、Git-aware branch/worktree routing、baseline、experiment、paper、interaction 等结构化记录；Git 行为也通过 artifact 暴露，而不是单独提供 public git namespace。`bash_exec` 则是长期 shell 任务的执行和监控面，支持 detach、await、read、kill、list、history 等模式。([GitHub][6])

因此一次真实研究 turn 通常是：

```text
读已有 quest 状态
        ↓
需要长期执行时用 bash_exec 跑训练/评估
        ↓
用 artifact 记录 baseline、实验、branch、paper bundle、进度
        ↓
把可复用经验写入 memory
        ↓
用 artifact.interact(...) 给用户/连接器同步进度
```

`artifact.interact(...)` 很核心，因为它把用户可见更新、mailbox polling、connector delivery、threaded continuity、附件交付放在一起；长时间运行时用户后续消息不会开启第二个 runner，而是进入队列，再被 `artifact.interact(...)` 消费。([GitHub][5])

---

## 7. UI/Canvas 不是数据库图，而是从持久状态重建出来的研究地图

Web 工作区里常见几个视图：

```text
Explorer  看 quest 文件树和产物
Canvas    看研究分支、阶段、事件图
Details   看当前状态摘要
Memory    看可复用记忆
Studio/Copilot  看执行线程、介入、继续
```

Guided workflow 建议用户按 top bar → explorer → file → canvas → details → memory → copilot/studio 的顺序理解工作区；并强调不要只看图，要点击文件和节点核对证据。([GitHub][3])

Canvas 的实现也很重要：它不是一个单独的权威 graph database。文档说 workflow 和 Canvas 都是从 core quest documents、recent runs、recent artifacts、`.ds/events.jsonl`、Codex history 等材料重建出来的。当前有 branch view、event view、stage view 三种 practical Canvas：branch view 来自 Git refs 和 branch metadata；event view 来自 durable artifact records 和 raw quest events；stage view 则把 traces 按 branch 和 inferred stage key 聚合。([GitHub][5])

所以 Canvas 应该理解为：

```text
Git 拓扑 + artifact + event log 重建出的 operational map
```

而不是完全语义化、完全权威的因果依赖图。官方文档也明确提醒：当前 Canvas 不是完整 workflow state machine，也不是完整 semantic dependency graph；当前 gap 包括 active_anchor 推进不够强、事件/阶段边更多是时间顺序边。([GitHub][5])

---

## 8. 用一个总流程图理解

```text
安装/启动
  npm install -g @researai/deepscientist
  ds / ds --here
        ↓
本地 runtime
  JS launcher 准备 uv/Python runtime
  Python daemon 启动 Web/TUI/API/connectors
        ↓
创建 quest
  Start Research 表单
  → 编译 kickoff prompt
  → 持久化 startup_contract
  → 创建 ~/DeepScientist/quests/<id>/ Git 仓库
        ↓
研究执行循环
  用户消息 / connector 消息
  → daemon 入队和调度 turn
  → 选择 active skill
  → PromptBuilder 组装 prompt
  → runner 执行 agent
  → agent 通过 memory / artifact / bash_exec 工作
        ↓
研究阶段推进
  scout / baseline / idea / experiment / analysis-campaign / write / finalize
  decision 跨阶段处理路线选择、阻塞、分支、继续
        ↓
状态沉淀
  quest files
  Git branches / commits / worktrees
  artifacts
  memory cards
  bash logs
  events.jsonl
        ↓
可视化和协作
  Explorer / Canvas / Details / Memory / Studio
  TUI / Weixin / QQ / Telegram / WhatsApp / Feishu 等连接器
        ↓
下一轮
  基于已有结果、失败路径、记忆和 evidence 继续推进
```

---

## 9. 我对这个项目的判断

这个项目的设计重点不在“模型一次性想出科学发现”，而在**把研究过程工程化、持久化、可接管、可审计**。它的强项是：一个 quest 一个 Git repo；baseline、实验、写作和记忆都落盘；runner 可以替换；Web/TUI/connector 共享同一个 daemon 和 quest 状态。它当前的弱点也比较清楚：stage progression 不是强自动状态机，Canvas 边也主要是从事件和分支重建的操作视图，而非严格的证据因果图。换句话说，它更像一个“本地 AI 研究操作系统/工作台”的雏形，而不是一个完全闭环、无需人类判断的 autonomous scientist。

[1]: https://github.com/ResearAI/DeepScientist "GitHub - ResearAI/DeepScientist: Now, Stronger AI Pushes Frontiers, Stronger Our Shared Future. · GitHub"
[2]: https://github.com/ResearAI/DeepScientist/blob/main/docs/en/13_CORE_ARCHITECTURE_GUIDE.md "DeepScientist/docs/en/13_CORE_ARCHITECTURE_GUIDE.md at main · ResearAI/DeepScientist · GitHub"
[3]: https://github.com/ResearAI/DeepScientist/blob/main/docs/en/12_GUIDED_WORKFLOW_TOUR.md "DeepScientist/docs/en/12_GUIDED_WORKFLOW_TOUR.md at main · ResearAI/DeepScientist · GitHub"
[4]: https://github.com/ResearAI/DeepScientist/blob/main/docs/en/02_START_RESEARCH_GUIDE.md "DeepScientist/docs/en/02_START_RESEARCH_GUIDE.md at main · ResearAI/DeepScientist · GitHub"
[5]: https://github.com/ResearAI/DeepScientist/blob/main/docs/en/06_RUNTIME_AND_CANVAS.md "DeepScientist/docs/en/06_RUNTIME_AND_CANVAS.md at main · ResearAI/DeepScientist · GitHub"
[6]: https://github.com/ResearAI/DeepScientist/blob/main/docs/en/14_PROMPT_SKILLS_AND_MCP_GUIDE.md "DeepScientist/docs/en/14_PROMPT_SKILLS_AND_MCP_GUIDE.md at main · ResearAI/DeepScientist · GitHub"
