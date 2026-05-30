下面按“它到底是什么—主链路—每个阶段做什么—状态/文件—关键设计与风险点”来拆。这里分析的是仓库主线 `skills/idea-discovery/SKILL.md`，也就是 Claude Code / Cursor / Trae / Antigravity 等主线 skill；仓库文档也说明，真正的行为规范以各个 `SKILL.md` 为准，而不是 README 的概览说明。([GitHub][1])

## 1. 先定性：`idea-discovery` 不是一个传统程序，而是一个 Markdown 编排器

这个项目的 `idea-discovery` 本质上是一个 **Workflow 1 编排型 skill**：它自己不把所有逻辑写成 Python 函数，而是通过 `SKILL.md` 指令让 LLM agent 依次调用多个子 skill。主链路是：

```text
/research-lit
  → /idea-creator
  → /novelty-check
  → /research-review
  → /research-refine-pipeline
```

对应语义是“文献调研 → 生成 idea → 查新 → 外部批判评审 → 方法细化 + 实验规划”。它的最终产物是 `idea-stage/IDEA_REPORT.md`，再加上 top idea 的 `refine-logs/FINAL_PROPOSAL.md` 和 `refine-logs/EXPERIMENT_PLAN.md`。([GitHub][2])

所以它不是“点一下自动神奇出论文”的单体工具，而是一个 **多阶段、文件驱动、LLM 遵循协议执行** 的研究流程。

## 2. 主入口和默认控制参数

调用形式大概是：

```text
/idea-discovery "your research direction"
```

它期望输入是一个相对具体的研究方向，而不是“CV / NLP / RL”这种大类。项目 README 也特别强调，方向要具体，比如“factorized gap in discrete diffusion LMs”，而不是笼统的 “NLP”。([GitHub][3])

关键默认参数如下：

| 参数                    |           默认值 | 作用                                     |
| --------------------- | ------------: | -------------------------------------- |
| `PILOT_MAX_HOURS`     |            2h | 单个 pilot 预计超过 2 GPU 小时就跳过，标为需要人工 pilot |
| `PILOT_TIMEOUT_HOURS` |            3h | pilot 硬超时，超过就杀掉并收集部分结果                 |
| `MAX_PILOT_IDEAS`     |             3 | 最多并行 pilot 3 个 top ideas               |
| `MAX_TOTAL_GPU_HOURS` |            8h | idea 阶段所有 pilot 总 GPU 预算               |
| `AUTO_PROCEED`        |          true | checkpoint 后用户不回应就自动选择最优项继续            |
| `REVIEWER_MODEL`      |     `gpt-5.5` | 通过 Codex MCP 作为外部 reviewer             |
| `OUTPUT_DIR`          | `idea-stage/` | idea 阶段所有主要输出目录                        |
| `ARXIV_DOWNLOAD`      |         false | 默认只取 arXiv 元数据，不下载 PDF                 |
| `COMPACT`             |         false | 是否额外写一个短版 `IDEA_CANDIDATES.md`         |
| `REF_PAPER`           |         false | 可指定参考论文，让流程围绕“改进某篇论文”展开                |

这些常量在 `idea-discovery/SKILL.md` 里明确定义，README 的 Customization 部分也把 pilot 预算、并行 idea 数、GPU 总预算、自动推进和 arXiv 下载列为可调项。([GitHub][2])

## 3. 详细流程

### Phase 0：读取 Research Brief

流程一开始会先找项目根目录或传入路径里的 `RESEARCH_BRIEF.md`。如果存在，就把它作为主上下文，而不是只依赖 slash command 后面的一句话。它会抽取：

```text
problem statement
constraints: compute / data / timeline / venue
用户已尝试过什么
哪些方向失败了
domain knowledge
non-goals
已有结果
```

如果同时存在 brief 和一行 `$ARGUMENTS`，brief 里的细节优先，命令参数只提供方向。([GitHub][2])

这个设计的意义是：它希望把“找 idea”从纯 prompt brainstorming 变成 **带约束的研究规划**。如果没有 brief，就退化为普通的一行研究方向。

### Phase 0.5：可选参考论文总结

如果你传了：

```text
/idea-discovery "topic" — ref paper: https://arxiv.org/abs/xxxx.xxxxx
```

它会先处理参考论文。arXiv URL 会调用 `/arxiv "ARXIV_ID" — download` 抓 PDF；本地 PDF 就直接读前 5 页；其他 URL 用 WebFetch。然后生成：

```text
idea-stage/REF_PAPER_SUMMARY.md
```

里面包括标题、作者、venue、核心方法、主要结果、局限、开放问题、潜在改进方向；后续 Phase 1 的 `/research-lit` 和 Phase 2 的 `/idea-creator` 都会把这份 summary 当作额外上下文。([GitHub][2])

这一步使它支持一种很实用的模式：不是“从零找方向”，而是“围绕这篇 paper 找可发表的改进点”。

### Phase 1：文献地形图 `/research-lit`

`idea-discovery` 会调用 `/research-lit` 来做 landscape mapping。一个很关键的细节是：如果用户没有显式指定 `— sources:`，`idea-discovery` 会自动把 Gemini 加进检索源：

```text
/research-lit "$ARGUMENTS" — sources: all, gemini
```

如果用户显式传了 `— sources:`，它不会擅自追加 Gemini；例如传 `— sources: all` 就会按用户指定执行，不自动加。Gemini 不可用时会 graceful skip，不中断流程。([GitHub][2])

`/research-lit` 的源选择本身比较复杂。默认 `all` 只覆盖 Zotero、Obsidian、本地 PDF、Web/arXiv 这类默认源；Semantic Scholar、DeepXiv、Exa、Gemini、OpenAlex 都是 opt-in，需要显式列出。它的 source table 包括 Zotero、Obsidian、本地 PDFs、Web、Semantic Scholar、DeepXiv、Exa、Gemini、OpenAlex。([GitHub][4])

这一阶段产出的是：

```text
sub-directions
approach clusters
recent papers
open problems
structural gaps
recurring limitations
```

并在 checkpoint 给用户看。如果用户说“太宽了”“不要 X”“更关注 Y”，它会修改 query 重新跑 `/research-lit`；如果用户不回应且 `AUTO_PROCEED=true`，就进入下一阶段。([GitHub][2])

### Phase 2：idea 生成、过滤、pilot `/idea-creator`

第二阶段调用：

```text
/idea-creator "$ARGUMENTS"
```

输入包括 Phase 1 的 landscape context；如果有 `REF_PAPER_SUMMARY.md`，也会要求 idea 围绕参考论文做扩展或改进。([GitHub][2])

`/idea-creator` 里面又细分成几步：

1. 如果 `research-wiki/` 存在，它先读 `query_pack.md`，把已有 gap、失败 idea、已知 prior work 作为上下文和 banlist；wiki 太旧会尝试 rebuild。([GitHub][5])
2. 先扫描 `papers/`、`literature/`，再搜索近两年顶会和近 6 个月 arXiv，用 5 种以上 query formulation，读 top 10–15 篇论文的摘要和 intro。([GitHub][5])
3. 通过 Codex MCP 调外部 reviewer model 做 divergent brainstorming，要求生成 8–12 个具体研究 idea，每个 idea 都要有 summary、核心 hypothesis、最小可行实验、贡献类型、风险级别、预计 effort。([GitHub][5])
4. 对 idea 做 first-pass filtering：可行性、计算成本、数据可用性、实现复杂度、2–3 次 quick novelty search、impact “so what?” test；通常 8–12 个会降到 4–6 个。([GitHub][5])
5. 对 surviving ideas 做 deep validation：调用 `/novelty-check`，再让外部模型 devil’s advocate，指出 reviewer 最强反对意见、最可能失败模式，并排序推荐。([GitHub][5])
6. 对 top 2–3 个 idea 做并行 pilot：每个 pilot 是单 seed、小数据、小 epoch，目标 30 分钟到 2 小时内给出正/负 empirical signal；超过 `PILOT_TIMEOUT_HOURS` 就杀掉，结果按 GPU-hours 预算汇总。([GitHub][5])

这一步最后写：

```text
idea-stage/IDEA_REPORT.md
```

报告结构包括 landscape summary、recommended ideas、eliminated ideas、pilot experiment results、suggested execution order、next steps。([GitHub][5])

它的关键价值观很明确：**empirical signal > theoretical appeal**。也就是说，pilot 有正信号的 idea 会优先于“听起来很优雅但没有实验信号”的 idea；负结果也会被记录，避免以后重复踩坑。([GitHub][2])

### Phase 3：深度查新 `/novelty-check`

`idea-discovery` 对 top idea，尤其是有正 pilot signal 的 idea，再跑：

```text
/novelty-check "[top idea description]"
```

查新的核心动作包括：

```text
抽取 3–5 个核心技术 claim
对每个 claim 做多源检索
每个 claim 至少 3 种 query formulation
覆盖 arXiv / Google Scholar / Semantic Scholar
检查 2024–2026 近年论文
读取可能重叠论文的 abstract 和 related work
调用 Codex MCP xhigh 做 cross-model novelty 判断
```

输出包含 closest prior work、overlap、key difference、overall novelty score、PROCEED / PROCEED WITH CAUTION / ABANDON 建议。([GitHub][6])

一个重要细节是，它要求 prior-work 表里的论文走 `verify_papers.py` 预检索验证。如果 helper 不可用，不是直接编造或静默丢弃，而是标 `[UNVERIFIED]` 并把不确定性暴露出来。([GitHub][6])

这一阶段的 gate 很硬：如果 idea 已经被发表，就从 `IDEA_REPORT.md` 里淘汰。([GitHub][2])

### Phase 4：外部批判评审 `/research-review`

对 surviving top idea，流程调用：

```text
/research-review "[top idea with hypothesis + pilot results]"
```

`research-review` 会先收集研究上下文，再把完整 briefing 发给 Codex MCP 的外部 reviewer，要求它以 NeurIPS / ICML senior reviewer 的视角审稿：找逻辑漏洞、缺失实验、叙事弱点、贡献是否足够。后续可以通过 `codex-reply` 继续追问，例如“最小补充实验是什么”“怎样做 results-to-claims matrix”“写一份 mock review”。([GitHub][7])

这一步的输出不是简单“好/不好”，而是要更新 `IDEA_REPORT.md`：

```text
reviewer score
weaknesses
minimum viable improvements
experimental design feedback
revised plan
```

`idea-discovery` 特别要求：给 reviewer 的 prompt 里要诚实包含 negative pilot 和 failed pilot，不能只报好消息。([GitHub][2])

### Phase 4.5：方法细化 + 实验规划 `/research-refine-pipeline`

这一步是 `idea-discovery` 相比简单 idea generator 更重的部分。它调用：

```text
/research-refine-pipeline "[top idea description + pilot results + reviewer feedback]"
```

该 pipeline 又串了两个子流程：

```text
/research-refine
  → /experiment-plan
```

目标是把 top idea 从“一个可能的 idea”变成“一个能开工的 proposal + 实验 roadmap”。`research-refine-pipeline` 的默认输出包括 `FINAL_PROPOSAL.md`、`REVIEW_SUMMARY.md`、`REFINEMENT_REPORT.md`、`EXPERIMENT_PLAN.md`、`EXPERIMENT_TRACKER.md`、`PIPELINE_SUMMARY.md`。([GitHub][8])

`/research-refine` 的核心机制是 **Problem Anchor**：

```text
先冻结问题锚点
写 initial proposal
用外部 reviewer 评 7 个维度
根据反馈修 proposal
继续同一 thread re-evaluate
直到 overall score >= 9 且 READY，或最多 5 轮
```

7 个维度包括 Problem Fidelity、Method Specificity、Contribution Quality、Frontier Leverage、Feasibility、Validation Focus、Venue Readiness，其中权重偏向 Problem Fidelity、Method Specificity、Contribution Quality、Frontier Leverage。([GitHub][9])

`/experiment-plan` 则把稳定后的 proposal 转为 claim-driven roadmap。它先冻结 paper claims，再设计 compact experiment blocks：main anchor result、novelty isolation、simplicity/elegance check、frontier necessity check、failure analysis，然后写 run order、compute budget、decision gates、must-run vs nice-to-have。([GitHub][10])

这一步之后，用户会看到一个 checkpoint：

```text
Problem anchor
Method thesis
Dominant contribution
Must-run experiments
First 3 runs to launch
Proceed to implementation?
```

如果用户不干预且 `AUTO_PROCEED=true`，就进入最终报告；如果 reviewer score < 6 或 pilot 很弱，lite mode 会只跑 `/research-refine`，跳过 `/experiment-plan`，并在报告里注明风险。([GitHub][2])

### Phase 5：最终报告

最后它把所有信息汇总回：

```text
idea-stage/IDEA_REPORT.md
```

报告模板包括：

```text
Executive Summary
Literature Landscape
Ranked Ideas
Recommended Idea
Backup Ideas
Eliminated Ideas
Refined Proposal links
Experiment Plan links
Next Steps
```

top idea 会包含 pilot、novelty、reviewer score、next step；被淘汰的 idea 也会记录淘汰理由。下一步通常是 `/run-experiment` 或 `/auto-review-loop`，也可以用 `/research-pipeline` 接着跑完整端到端流程。([GitHub][2])

如果 `COMPACT=true`，它还会写一个短文件：

```text
idea-stage/IDEA_CANDIDATES.md
```

只保留 top 3–5 个 surviving ideas，方便短上下文模型和 session recovery 使用。([GitHub][2])

## 4. 文件和状态流转

可以把它看成一个文件协议驱动的 pipeline：

```text
输入:
  $ARGUMENTS
  RESEARCH_BRIEF.md? 
  ref paper?
  research-wiki/?
  papers/ / literature/?

中间:
  idea-stage/REF_PAPER_SUMMARY.md
  .aris/verify-papers/verified_papers.json
  idea-stage/IDEA_REPORT.md
  refine-logs/REFINE_STATE.json
  refine-logs/round-*.md
  refine-logs/score-history.md

最终:
  idea-stage/IDEA_REPORT.md
  refine-logs/FINAL_PROPOSAL.md
  refine-logs/EXPERIMENT_PLAN.md
  refine-logs/EXPERIMENT_TRACKER.md
  idea-stage/IDEA_CANDIDATES.md?   # compact=true 时
```

`research-refine` 还有显式 checkpoint recovery：它会写 `refine-logs/REFINE_STATE.json`，包含 phase、round、threadId、last_score、last_verdict、status、timestamp；如果 24 小时内中断，可以恢复到下一个 phase。([GitHub][9])

如果启用了 `research-wiki/`，`/idea-creator` 会读取 wiki 的 `query_pack.md` 来避免重复生成已失败的 idea，并在结束时把推荐 idea 和淘汰 idea 都写成 wiki idea pages，同时记录 inspired_by / addresses_gap 等边。([GitHub][5])

## 5. 人机交互逻辑

它不是完全黑箱自动跑到底，而是每个关键阶段都有 checkpoint：

```text
文献调研后：确认 scope
idea 生成后：选择 idea 或要求重生成
方法细化后：确认 proposal / experiment plan
最终报告：给出 next step
```

但默认 `AUTO_PROCEED=true`，所以用户不回应时，它会自动选择 top-ranked option 继续。([GitHub][2])

这很适合“晚上放着跑”的体验，但实际研究中我会建议把：

```text
— AUTO_PROCEED: false
```

用于真正重要的方向筛选，避免它在早期 scope 错了之后一路自动放大错误。

## 6. 这个流程的设计亮点

第一，它把 idea 发现从“LLM brainstorm”提升成了 **evidence-ranked idea selection**。不是只生成 8–12 个 idea，而是要求 literature landscape、feasibility filter、quick novelty、deep novelty、devil’s advocate、pilot signal、reviewer score 一层层压缩。`idea-discovery` 的 key rules 也明确写着不要跳 phase、要早杀 idea、正向 pilot 信号优先于理论吸引力、失败 idea 也要记录。([GitHub][2])

第二，它有 **反重复记忆**。如果启用 Research Wiki，已读论文、gap、失败 idea 都会被下次 ideation 读取；失败 idea 不再只是废料，而是 future ideation 的 banlist / anti-repetition memory。([GitHub][1])

第三，它有 **跨模型审查**。主执行者负责读文献、写文件、跑实验；外部 reviewer 通过 Codex MCP 做 xhigh critique。AGENT_GUIDE 也把 executor 和 reviewer 的不同模型家族作为 cross-model protocol 的核心原则。([GitHub][1])

第四，它把 idea 最终落到 **proposal + experiment plan**，而不是停在“一个点子”。这点通过 `/research-refine-pipeline` 完成，最终给出 `FINAL_PROPOSAL.md`、`EXPERIMENT_PLAN.md`、`EXPERIMENT_TRACKER.md`，直接进入 `/run-experiment` 或 `/experiment-bridge`。([GitHub][8])

## 7. 需要注意的坑

最重要的一点：这不是一个强约束的传统软件 pipeline，而是 **LLM agent 按 Markdown 协议执行**。如果 agent 没有 Codex MCP、没有 Gemini CLI、没有 GPU、没有本地论文库，它会 graceful degrade，但输出质量会明显下降。`/research-lit` 的多个源都遵循“不可用就跳过或降级”的策略；例如论文验证 helper 不可用时，会把候选论文标为 `[UNVERIFIED]`，而不是阻塞整个流程。([GitHub][4])

第二，pilot experiment 是最理想化也最脆弱的一环。`/idea-creator` 设计上要求 top 2–3 ideas 各自跑一个最小 pilot，并用 `/run-experiment` 和 `/monitor-experiment` 收集信号；但如果没有现成代码框架、数据 pipeline 或 GPU 配置，pilot 会被跳过并标为 “needs pilot validation”。([GitHub][5])

第三，文档里存在一点版本命名混用。部分 README 和 skill 描述还写 “GPT-5.4 xhigh”，但 `idea-discovery` 和 `idea-creator` 的常量已经写 `REVIEWER_MODEL = gpt-5.5`；AGENT_GUIDE 也说明默认 reviewer model 是 `gpt-5.5`，legacy `gpt-5.4` 可通过 reviewer-model 指定。([GitHub][2])

第四，AGENT_GUIDE 的通用 cross-model protocol 说 reviewer call 应该使用 fresh thread，避免 narrative accumulation 抬高分数；但 `research-refine` 的具体流程要求保存 `threadId` 并用 `codex-reply` 做后续 re-evaluation。由于 AGENT_GUIDE 自己声明“如果和 SKILL.md 冲突，SKILL.md wins”，这里应理解为：审计类 review 更强调 fresh thread，而 method refinement 里同线程复评是有意设计。([GitHub][1])

## 8. 我对这个 idea-discovery 流程的总结

它的核心思路可以概括成一句话：

> 先用多源文献检索建立问题空间，再让外部 LLM 生成 8–12 个可实验 idea，然后用 feasibility、novelty、devil’s advocate 和小规模 pilot 层层淘汰，最后把 top idea 固化成 problem-anchored proposal 和 claim-driven experiment plan。

它最强的地方不是“生成 idea”，而是 **把 idea 生成变成可审计的淘汰流程**：每个 idea 为什么留下、为什么淘汰、哪个 prior work 最接近、pilot 有没有信号、reviewer 最大反对意见是什么，都会被写进 `IDEA_REPORT.md`。这使它更像一个研究项目的 early-stage decision log，而不只是一个 brainstorming prompt。

[1]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/AGENT_GUIDE.md "raw.githubusercontent.com"
[2]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/idea-discovery/SKILL.md "raw.githubusercontent.com"
[3]: https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep "GitHub - wanshuiyin/Auto-claude-code-research-in-sleep: ARIS ⚔️ (Auto-Research-In-Sleep) — Lightweight Markdown-only skills for autonomous ML research: cross-model review loops, idea discovery, and experiment automation. No framework, no lock-in — works with Claude Code, Codex, OpenClaw, or any LLM agent. · GitHub"
[4]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/research-lit/SKILL.md "raw.githubusercontent.com"
[5]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/idea-creator/SKILL.md "raw.githubusercontent.com"
[6]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/novelty-check/SKILL.md "raw.githubusercontent.com"
[7]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/research-review/SKILL.md "raw.githubusercontent.com"
[8]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/research-refine-pipeline/SKILL.md "raw.githubusercontent.com"
[9]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/research-refine/SKILL.md "raw.githubusercontent.com"
[10]: https://raw.githubusercontent.com/wanshuiyin/Auto-claude-code-research-in-sleep/main/skills/experiment-plan/SKILL.md "raw.githubusercontent.com"
