# https://github.com/aiming-lab/AutoResearchClaw

下面我把**从用户输入一个研究想法，到 Stage 8 完成“创意 / 假设生成”**的全过程拆开讲。这里的“创意生成完成”，我按项目代码里的边界定义为：

> `stage-08/hypotheses.md` 已生成，并且如果条件允许，`stage-08/novelty_report.json` 和 `hitl/idea_workshop.json` 也已保存。
> 后面的实验设计、代码生成、实验运行、论文写作不算在这次“创意生成阶段”内。

---

## 0. 先看总链路：它不是直接脑暴，而是“文献驱动的创意生成”

AutoResearchClaw 的入口看起来像一句命令：

```bash
researchclaw run --topic "your research idea" --auto-approve
```

或者 Co-Pilot 模式：

```bash
researchclaw run --topic "your research idea" --mode co-pilot
```

README 对这个项目的定位是：输入一个研究 topic，系统用真实文献、实验、审稿和 LaTeX 写作一路生成论文；文献来源包括 OpenAlex、Semantic Scholar 和 arXiv，并强调不是幻造 references。([GitHub][1])

真正到“创意生成完成”的阶段链是：

```text
用户 topic
  ↓
Stage 01 TOPIC_INIT
  生成 goal.md，把一句话研究想法变成 SMART research goal
  ↓
Stage 02 PROBLEM_DECOMPOSE
  生成 problem_tree.md，把问题拆成子问题、优先级、风险
  ↓
Stage 03 SEARCH_STRATEGY
  生成 search_plan.yaml / sources.json / queries.json
  ↓
Stage 04 LITERATURE_COLLECT
  用 queries 去真实学术 API 检索论文，生成 candidates.jsonl / references.bib
  ↓
Stage 05 LITERATURE_SCREEN
  过滤候选论文，生成 shortlist.jsonl；这是一个 gate
  ↓
Stage 06 KNOWLEDGE_EXTRACT
  从 shortlist 提取结构化 evidence cards，生成 cards/*.md
  ↓
Stage 07 SYNTHESIS
  从知识卡片归纳 topic clusters / gaps / opportunities，生成 synthesis.md
  ↓
Stage 08 HYPOTHESIS_GEN
  多角色生成 hypotheses，合成最终 hypotheses.md
  ↓
HITL guidance / Idea Workshop / Novelty check
  保存 hitl/idea_workshop.json 和 novelty_report.json
```

项目的 `Stage` 枚举明确把 1–2 归入 Research Scoping，3–6 归入 Literature Discovery，7–8 归入 Knowledge Synthesis；其中 Stage 7 是 `SYNTHESIS`，Stage 8 是 `HYPOTHESIS_GEN`。([GitHub][2])

---

# 1. CLI 启动：把命令行参数变成一次 run

用户执行 `researchclaw run` 后，会进入 `cmd_run(args)`。这个函数会先解析 config、topic、output、from-stage、to-stage、auto-approve、resume、HITL 模式等参数。代码里 `_generate_run_id(topic)` 会用 UTC 时间戳加 topic hash 生成形如 `rc-YYYYMMDD-HHMMSS-xxxxxx` 的运行 ID。([GitHub][3])

随后系统会创建本次运行目录：

```text
artifacts/<run_id>/
```

如果用户没有显式给 `--output`，默认输出目录就是 `artifacts/{run_id}`。CLI 还会把当前 config 复制到 run directory 里，确保这次运行是自描述的，也就是以后看 artifact 时能知道当时的 topic、profile、LLM provider、实验配置等。([GitHub][3])

如果启用了 HITL，CLI 会创建 `HITLSession`，并接上 CLI 交互适配器或 scripted intervention 文件；最后调用 `execute_pipeline(...)`，把 `run_dir`、`run_id`、`config`、`adapters`、`from_stage`、`to_stage`、`auto_approve_gates` 等全部传给 pipeline runner。([GitHub][3])

这一层的意义是：**它不生成创意，只负责把一次研究任务实例化为一个可恢复、可追踪、有 artifact 目录的 pipeline run。**

---

# 2. Pipeline runner：按 23 个 stage 顺序调度

`execute_pipeline` 会遍历 `STAGE_SEQUENCE`，从 `from_stage` 开始逐个执行 stage。每个 stage 会打印类似：

```text
[rc-...] Stage 03/23 SEARCH_STRATEGY — running...
```

然后调用 `execute_stage(...)` 真正执行该阶段。runner 还会检查取消信号、成本预算、checkpoint、失败/暂停/拒绝状态等。([GitHub][4])

真正的 stage 分发在 `executor.py` 的 `_STAGE_EXECUTORS` 里。前 8 个 stage 的映射是：

```python
Stage.TOPIC_INIT          -> _execute_topic_init
Stage.PROBLEM_DECOMPOSE  -> _execute_problem_decompose
Stage.SEARCH_STRATEGY    -> _execute_search_strategy
Stage.LITERATURE_COLLECT -> _execute_literature_collect
Stage.LITERATURE_SCREEN  -> _execute_literature_screen
Stage.KNOWLEDGE_EXTRACT  -> _execute_knowledge_extract
Stage.SYNTHESIS          -> _execute_synthesis
Stage.HYPOTHESIS_GEN     -> _execute_hypothesis_gen
```

这说明“创意生成”不是单函数完成的，而是前 8 个 executor 串起来完成的。([GitHub][5])

`execute_stage` 还做了几件很关键的工程工作：创建 `stage-XX` 目录，检查该 stage 所需输入文件是否存在，创建 LLM client，创建 `PromptManager`，调用对应 executor，最后验证输出文件或目录是否存在且非空。如果缺输入或缺输出，stage 会被标为 failed/retry，而不是静默继续。([GitHub][5])

---

# 3. Prompt 系统：每一步不是硬编码自然语言，而是可替换 prompt

项目把 LLM-facing prompt 放在 `prompts.default.yaml` 里，并说明用户可以复制这个文件、改 prompt，然后在 config 里指向自定义版本。也就是说，创意生成的行为不是完全写死在 Python 里，而是通过 `PromptManager` 渲染各 stage 的 prompt。([GitHub][6])

和创意生成直接相关的默认 prompt 包括：

| Stage | Prompt 名             | 要求                                                                                                 |
| ----- | -------------------- | -------------------------------------------------------------------------------------------------- |
| 01    | `topic_init`         | 创建 SMART research goal，包含 Topic、Scope、SMART Goal、Constraints、Success Criteria                      |
| 02    | `problem_decompose`  | 至少拆出 4 个 prioritized sub-questions，包含 Source、Sub-questions、Priority Ranking、Risks                  |
| 03    | `search_strategy`    | 生成 3 个以上检索策略，每个 3–5 个短 query，总计至少 8 个 query                                                        |
| 04    | `literature_collect` | 生成候选论文 JSON，至少 20 行；但实际代码优先用真实 API                                                                 |
| 05    | `literature_screen`  | 严格筛选 off-topic papers，输出 relevance_score、quality_score、keep_reason                                 |
| 06    | `knowledge_extract`  | 从 shortlist 提取知识卡片，字段包括 problem、method、data、metrics、findings、limitations、citation                  |
| 07    | `synthesis`          | 输出 Cluster Overview、Cluster 1..N、Gap 1..N、Prioritized Opportunities                                |
| 08    | `hypothesis_gen`     | 从 synthesis 生成至少 2 个 falsifiable hypotheses，每个要有 rationale、measurable prediction、failure condition |

这些 prompt 的默认内容都在 `prompts.default.yaml` 中。([GitHub][6])

---

# 4. Stage 01：Topic Init，把一句话变成研究目标

Stage 1 的函数是 `_execute_topic_init`。它读取：

```python
config.research.topic
config.research.domains
config.project.name
config.research.quality_threshold
```

如果有 LLM，就调用 `PromptManager.for_stage("topic_init", ...)`，让模型生成 `goal.md`。如果没有 LLM，则用 fallback 模板生成一个基本版 Research Goal，至少包含 topic、scope、constraints、success criteria 等。代码还会调用硬件检测相关函数，并生成 `hardware_profile.json`。([GitHub][7])

这一步的作用不是产生“新创意”，而是**把用户输入的粗糙想法钉住边界**。例如用户只说“做一个关于 LoRA 的研究”，Stage 1 需要把它变成更像研究计划的形式：

```markdown
# Research Goal

## Topic
...

## Scope
...

## SMART Goal
...

## Constraints
...

## Success Criteria
...
```

这一步很重要，因为后续 search strategy、literature screen、hypothesis generation 都会围绕这个 topic 和 goal 展开。如果这里跑偏，后面会连锁跑偏。

---

# 5. Stage 02：Problem Decompose，把研究目标拆成子问题

Stage 2 的 prompt 要求“至少 4 个 prioritized sub-questions”，并输出 Source、Sub-questions、Priority Ranking、Risks。([GitHub][6])

它读取 Stage 1 产出的 `goal.md`，然后生成：

```text
stage-02/problem_tree.md
```

这一步的关键不是找论文，而是形成一个**检索和假设生成的中间语义结构**。例如：

```markdown
## Sub-questions
1. 这个领域当前的主要方法是什么？
2. 哪些评价协议不一致？
3. 哪些 baseline 经常被忽略？
4. 哪些失败场景还没有被充分研究？

## Priority Ranking
...

## Risks
...
```

后面的 Stage 3 不会直接拿用户 topic 去搜索，而是会读取 `problem_tree.md`，让检索策略覆盖核心问题、相关方法、benchmark、理论基础、应用场景等。([GitHub][6])

---

# 6. Stage 03：Search Strategy，设计检索计划

Stage 3 的 executor 是 `_execute_search_strategy`。它读取 Stage 2 的 `problem_tree.md` 和当前 topic，然后调用 `search_strategy` prompt。LLM 期望返回一个 JSON，其中包括：

```json
{
  "search_plan_yaml": "...",
  "sources": [...]
}
```

代码会把 `search_plan_yaml` 解析成 YAML plan，把 sources 保存成 JSON。([GitHub][8])

如果 LLM 不可用或解析失败，Stage 3 有 fallback plan。fallback 会从 topic 中抽取关键词，构造 `keyword_core`、`backward_forward_citation` 等策略；默认过滤条件包括 `min_year: 2020`、英文、偏好 peer-reviewed，并设置 title/DOI hash 去重和 fuzzy threshold。([GitHub][8])

Stage 3 最后会写出三个文件：

```text
stage-03/search_plan.yaml
stage-03/sources.json
stage-03/queries.json
```

其中 `queries.json` 很关键。后面的真实文献搜索不是直接读 `search_plan.yaml`，而是主要读取里面抽取出来的短 queries 和 `year_min`。如果 query 太少，代码还会补充一些 variants，例如 `survey`、`benchmark`、`comparison`、`deep learning` 等后缀，尽量保证检索覆盖面。([GitHub][8])

这一阶段的创意贡献是：**把一个研究问题变成多个可执行检索入口**。这决定了后续 evidence pool 的质量。

---

# 7. Stage 04：Literature Collect，优先走真实学术 API

Stage 4 的 executor 是 `_execute_literature_collect`。它读取：

```text
stage-03/queries.json
```

拿到：

```json
{
  "queries": [...],
  "year_min": 2020
}
```

然后尝试用真实 API 检索，而不是直接让 LLM 编论文。代码注释里明确写着“prefer real APIs, fallback to LLM”。具体调用的是：

```python
search_papers_multi_query(
    expanded_queries,
    limit_per_query=40,
    year_min=year_min,
    s2_api_key=config.llm.s2_api_key,
)
```

日志信息显示检索顺序覆盖 OpenAlex、Semantic Scholar 和 arXiv。检索成功后，每篇 paper 会转成 dict，加入 `collected_at`，并转成 BibTeX entry。([GitHub][8])

这一步会写出：

```text
stage-04/candidates.jsonl
stage-04/references.bib
stage-04/search_meta.json
```

如果有额外 web context，还可能写：

```text
stage-04/web_context.md
stage-04/web_search_result.json
```

`search_meta.json` 记录 `real_search` 是否成功、使用了哪些 queries、`year_min`、候选总数、BibTeX 条目数和时间戳。([GitHub][8])

这一步非常关键：**后面的创意不是凭空生成，而是先建立一个 candidate literature pool**。

---

# 8. Stage 05：Literature Screen，筛掉噪声论文

Stage 5 的 executor 是 `_execute_literature_screen`。它读取：

```text
stage-04/candidates.jsonl
```

然后先做一个便宜的 keyword relevance pre-filter。代码会从 topic 和 domains 抽关键词，检查每篇候选论文的 title + abstract 是否至少命中一个关键词；如果完全没命中，就先丢掉。注释里还说明，阈值从 ≥2 放宽到 ≥1，是为了避免过度过滤。([GitHub][8])

为了节省 token，代码还会：

```text
abstract 最多保留 800 字符
去掉 authors 字段
候选文本总长度最多 30,000 字符
```

然后再让 LLM 做更严格的 relevance + quality screening。默认 prompt 要求返回：

```json
{
  "shortlist": [
    {
      "title": "...",
      "cite_key": "...",
      "relevance_score": 0.0-1.0,
      "quality_score": 0.0-1.0,
      "keep_reason": "...",
      "...": "preserve original fields"
    }
  ]
}
```

默认 prompt 还特别强调：要激进拒绝 off-topic papers，即使论文质量很高，但领域不相关也要拒绝。([GitHub][6])

最后写出：

```text
stage-05/shortlist.jsonl
```

Stage 5 也是 gate stage。`GATE_STAGES` 里包含 `LITERATURE_SCREEN`，如果这个 gate 被拒绝，rollback target 是 `LITERATURE_COLLECT`，也就是回到 Stage 4 重新收集文献。([GitHub][2])

这一阶段的作用是：**把“搜索到的论文”压缩成“可以作为创意依据的论文”。**

---

# 9. Stage 06：Knowledge Extract，把论文变成知识卡片

Stage 6 的 executor 是 `_execute_knowledge_extract`。它读取：

```text
stage-05/shortlist.jsonl
```

如果 Stage 4 有 `web_context.md`，它还会把 web context 截取前 10,000 字符拼进输入。然后创建：

```text
stage-06/cards/
```

并调用 `knowledge_extract` prompt。默认 prompt 要求模型返回 JSON cards，每张卡片包含：

```json
{
  "card_id": "...",
  "title": "...",
  "cite_key": "...",
  "problem": "...",
  "method": "...",
  "data": "...",
  "metrics": "...",
  "findings": "...",
  "limitations": "...",
  "citation": "..."
}
```

而且 prompt 明确要求：如果输入里有 `cite_key`，必须原样保留。([GitHub][6])

如果 LLM 不可用或没解析出 cards，代码会 fallback：从 shortlist 前 6 篇论文生成模板化 cards。每张 card 会写成一个 markdown 文件，字段包括 cite_key、problem、method、data、metrics、findings、limitations、citation。([GitHub][8])

输出形态大概是：

```text
stage-06/cards/card-1.md
stage-06/cards/card-2.md
...
```

单张 card 大概像这样：

```markdown
# Paper Title

## Cite_Key
...

## Problem
...

## Method
...

## Data
...

## Metrics
...

## Findings
...

## Limitations
...

## Citation
...
```

这一步是创意生成前最重要的“证据压缩层”：论文不再是长 abstract，而被压成能被 synthesis 阶段直接消费的 evidence cards。

---

# 10. Stage 07：Synthesis，把知识卡片变成研究机会空间

Stage 7 的 executor 是 `_execute_synthesis`。它读取前面产出的：

```text
stage-06/cards/*.md
```

但注意一个实现细节：代码只取排序后的前 24 个 markdown card：

```python
for path in sorted(Path(cards_path).glob("*.md"))[:24]:
    snippets.append(path.read_text(...))
```

然后拼成 `cards_context`。([GitHub][9])

如果有 LLM，Stage 7 会调用：

```python
PromptManager.for_stage(
    "synthesis",
    topic=config.research.topic,
    cards_context=cards_context,
    domain_context="",
)
```

同时还会注入 `_get_evolution_overlay(run_dir, "synthesis")`，也就是把历史运行经验或 self-evolution lessons 作为 prompt overlay 拼进去。([GitHub][9])

默认 `synthesis` prompt 要求输出：

```markdown
## Cluster Overview

## Cluster 1
...

## Cluster 2
...

## Gap 1
...

## Gap 2
...

## Prioritized Opportunities
...
```

这个 prompt 在 `prompts.default.yaml` 里写得很明确：`Produce merged synthesis output (topic clusters + research gaps)`。([GitHub][6])

如果没有 LLM，Stage 7 会生成 fallback synthesis：

```markdown
# Synthesis

## Cluster Overview
- Cluster A: Representation methods
- Cluster B: Training strategies
- Cluster C: Evaluation robustness

## Gap 1
Limited consistency across benchmark protocols.

## Gap 2
Under-reported failure behavior under distribution shift.

## Prioritized Opportunities
1. Unified experimental protocol
2. Robustness-aware evaluation suite
```

最后写出：

```text
stage-07/synthesis.md
```

这一步不是最终创意，但它定义了创意空间。它回答的问题是：

> 现有文献形成了哪些主题簇？
> 这些主题簇之间有什么缺口？
> 哪些缺口最值得变成实验假设？

---

# 11. Stage 08：Hypothesis Generation，正式生成创意

Stage 8 的 executor 是 `_execute_hypothesis_gen`。它首先读取：

```text
stage-07/synthesis.md
```

然后进入多角色生成逻辑。代码注释说明：默认 ML prompt bank 使用 `innovator / pragmatist / contrarian` 三类角色；HEP prompt bank 则可以切换成 `theorist / phenomenologist / experimentalist`。([GitHub][9])

核心调用是：

```python
_active_roles = _pm.debate_roles_hypothesis()

perspectives = _multi_perspective_generate(
    llm,
    _active_roles,
    variables={"topic": topic, "synthesis": synthesis},
    perspectives_dir=stage_dir / "perspectives",
)
```

也就是说，系统先不是直接让一个模型输出最终 hypothesis，而是让多个 perspective 各自写候选假设。([GitHub][9])

---

## 11.1 Innovator：负责大胆和新颖

`innovator` 的 system prompt 把它设定为大胆、创造性、跳出框架、追求 high-risk high-reward、会做跨领域类比、会提出反直觉假设的研究者。它的 user prompt 要求至少生成 2 个 novel / unconventional hypotheses，并且每个 hypothesis 必须满足：

```text
1. Novelty：不能只是已有方法的增量组合
2. Feasibility：单 GPU 30 分钟内可测试
3. Falsifiability：必须定义可拒绝该假设的具体 metric threshold
```

还要求每个假设包含 bold claim、cross-domain inspiration、基于 literature gaps 的 rationale、measurable prediction、failure condition 和 risk level。([GitHub][10])

这个角色的目的很明显：**把创意空间往新颖和高收益方向拉。**

---

## 11.2 Pragmatist：负责可执行和 baseline 意识

`pragmatist` 的 system prompt 把它设定为实际的 ML engineer，强调 computational feasibility、engineering simplicity、reliable baselines 和 incremental but solid improvements。它的 user prompt 要求生成至少 2 个 feasible / well-grounded hypotheses，并且每个 hypothesis 要包括：

```text
- concrete, testable claim
- clear methodology
- 为什么 limited compute 下可完成
- rationale based on proven techniques
- measurable prediction and failure condition
- resource requirements estimate
```

([GitHub][10])

这个角色的作用是：**把 Innovator 可能过于发散的想法拉回到能跑实验、能对比 baseline、能复现的范围内。**

---

## 11.3 Contrarian：负责反证、盲点和失败模式

`contrarian` 的 system prompt 把它设定为 rigorous devil’s advocate，任务是挑战假设、发现 blind spots、hidden failure modes 和 counter-evidence。它的 user prompt 要求从 synthesis 中生成至少 2 个 contrarian hypotheses，并要求挑战该领域的常见假设，说明主流看法可能错在哪里。([GitHub][10])

这个角色的作用是：**避免最后的创意只是“听起来合理的主流延伸”，而是主动考虑负结果、反例、失败模式和反直觉方向。**

---

# 12. 多角色之后：合成最终 hypotheses

如果 `_multi_perspective_generate` 成功返回了多个 perspectives，Stage 8 会调用：

```python
_synthesize_perspectives(
    llm,
    perspectives,
    "hypothesis_synthesize",
    _pm,
)
```

也就是说，多角色的输出不是直接拼接，而是再经过一个 synthesis prompt 合成成最终 hypotheses。([GitHub][9])

如果所有 perspective 都失败，代码不会把空上下文丢给 LLM 让它乱编，而是 fallback 到：

```python
_default_hypotheses(config.research.topic)
```

代码注释把这个称为“如果所有 debate perspectives failed，就 fall back to defaults instead of sending empty context to the LLM”。([GitHub][9])

最终的 `hypotheses.md` 应该是类似这样的结构：

```markdown
# Hypotheses

## H1: ...
### Rationale
...
### Measurable Prediction
...
### Failure Condition
...

## H2: ...
### Rationale
...
### Measurable Prediction
...
### Failure Condition
...
```

默认 `hypothesis_gen` prompt 明确要求“至少 2 个 falsifiable hypotheses”，并且每个都要有 rationale、measurable prediction、failure condition。([GitHub][6])

这里的关键点是：AutoResearchClaw 生成的“创意”不是普通 brainstorm title，而是**可证伪的研究假设**。每条创意都必须能被后续 Stage 9 的实验设计接住。

---

# 13. HITL guidance：人类可以在创意阶段介入

如果启用了 HITL，`executor.py` 在 stage 执行前可以接收 human guidance，并把它写到：

```text
stage-08/hitl_guidance.md
```

这个逻辑在 `_run_hitl_pre_stage` 中：如果 human input 带了 guidance，就创建对应 stage directory，并写入 `hitl_guidance.md`。([GitHub][5])

Stage 8 会专门检查这个文件：

```python
guidance_file = stage_dir / "hitl_guidance.md"
if guidance_file.exists():
    guidance = guidance_file.read_text(...).strip()
    if guidance and llm is not None:
        resp = llm.chat(...)
        hypotheses_md = resp.content
```

它会要求 LLM：

```text
Refine the following hypotheses based on this human guidance.
Produce improved hypotheses that incorporate the guidance.
```

([GitHub][9])

也就是说，用户的反馈不是仅仅作为注释保存，而是会真正改写 `hypotheses.md`。例如用户可以要求：

```text
加入 LoRA baseline
避免需要大规模预训练
把假设改成可以在 1 张 GPU 上 30 分钟内验证
增加 negative result 的对照设计
```

Stage 8 会把这些指导合并进最终 hypotheses。

---

# 14. Idea Workshop：设计上是协作式创意工作坊，但当前集成比较轻量

项目里有一个 `IdeaWorkshop` 类，说明它是给 Stage 7–8 使用的 collaborative hypothesis generation 框架。它定义了四个步骤：

```text
1. Brainstorm：生成多个候选 idea
2. Evaluate：按 novelty / feasibility / impact 评分
3. Refine：基于反馈迭代改进
4. Validate：对照文献检查新颖性
```

`IdeaCandidate` 的数据结构包括 title、description、novelty_notes、feasibility_notes、impact_notes、baselines、keywords、score、human_approved 等；`IdeaEvaluation` 则包含 novelty、feasibility、impact、overall、strengths、weaknesses、suggestions。([GitHub][11])

但要注意一个实现细节：Stage 8 当前并没有完整调用 `IdeaWorkshop.brainstorm()` 和 `IdeaWorkshop.evaluate()`。它是在生成完 `hypotheses_md` 后，创建一个 `IdeaWorkshop`，然后把整个 hypotheses 文本的前 500 字符塞成一个 title 为 `"Generated Hypothesis"` 的候选，并保存 workshop 状态。([GitHub][9])

保存位置是：

```text
hitl/idea_workshop.json
```

所以从架构设计上看，Idea Workshop 是很完整的；但从当前 Stage 8 集成看，它更像是**把最终假设登记到 HITL 协作状态里**，而不是已经完全实现“多候选 idea 自动评分和选择”的闭环。

---

# 15. Novelty check：用真实检索做早期查重 / 风险提示

Stage 8 写出 `hypotheses.md` 后，会做一个 non-blocking novelty check。代码会读取 Stage 4 的：

```text
stage-04/candidates.jsonl
```

解析成 `papers_seen`，然后调用：

```python
check_novelty(
    topic=config.research.topic,
    hypotheses_text=hypotheses_md,
    papers_already_seen=papers_seen,
    s2_api_key=config.llm.s2_api_key,
)
```

成功后写出：

```text
stage-08/novelty_report.json
```

如果 novelty check 失败，日志会 warning，但不会阻断 Stage 8；代码里明确写着 “Novelty check failed (non-blocking)”。([GitHub][9])

`check_novelty` 的逻辑是：从 topic 和 hypotheses 中提取关键词，构造最多 5 个搜索 query，然后调用真实学术检索 `search_papers_multi_query`；每篇候选论文会计算关键词 Jaccard 和 title similarity 的组合相似度，默认 `similarity_threshold` 是 0.25。返回报告字段包括：

```json
{
  "topic": "...",
  "hypotheses_checked": 2,
  "search_queries": [...],
  "similar_papers_found": 0,
  "novelty_score": 1.0,
  "assessment": "high",
  "similar_papers": [...],
  "recommendation": "proceed",
  "similarity_threshold": 0.25,
  "search_coverage": "full",
  "total_papers_retrieved": 30,
  "generated": "..."
}
```

如果检索覆盖不足，它会把 `assessment` 标成 `insufficient_data`，并给出 `proceed_with_caution`，避免误报“完美新颖”。([GitHub][12])

这一步不是审稿级 novelty proof，而是**早期相似工作风险提示**。它能挡住明显撞车的方向，但不能替代专家判断。

---

# 16. Stage 8 完成时，artifact 目录大概长这样

完成创意生成后，前 8 个阶段的关键文件大概是：

```text
artifacts/<run_id>/
  config.yaml
  checkpoint.json

  stage-01/
    goal.md
    hardware_profile.json
    stage_health.json

  stage-02/
    problem_tree.md
    topic_evaluation.json        # 如果可用，可能存在
    stage_health.json

  stage-03/
    search_plan.yaml
    sources.json
    queries.json
    stage_health.json

  stage-04/
    candidates.jsonl
    references.bib
    search_meta.json
    web_context.md               # 可选
    web_search_result.json        # 可选
    stage_health.json

  stage-05/
    shortlist.jsonl
    stage_health.json

  stage-06/
    cards/
      card-1.md
      card-2.md
      ...
    stage_health.json

  stage-07/
    synthesis.md
    stage_health.json

  stage-08/
    perspectives/
      innovator.md                # 具体文件名取决于 helper 实现
      pragmatist.md
      contrarian.md
    hitl_guidance.md              # 如果人类注入过 guidance
    hypotheses.md
    novelty_report.json           # 如果 novelty check 成功
    stage_health.json

  hitl/
    idea_workshop.json            # 如果 Stage 8 保存成功
```

`stage_health.json` 是 executor 在每个 stage 结束后写的健康记录，包含运行耗时、status、artifact 数量、error、timestamp 等。([GitHub][5])

---

# 17. “完成创意生成”的判定标准

从代码角度看，Stage 8 的核心完成条件是：

```text
stage-08/hypotheses.md 存在且非空
```

因为 `_execute_hypothesis_gen` 最后返回：

```python
StageResult(
    stage=Stage.HYPOTHESIS_GEN,
    status=StageStatus.DONE,
    artifacts=("hypotheses.md",) + novelty_artifacts,
    evidence_refs=("stage-08/hypotheses.md",),
)
```

如果 novelty check 成功，`novelty_report.json` 会加入 artifacts；如果 novelty check 失败，Stage 8 仍然可以 DONE，因为它是 non-blocking。([GitHub][9])

`execute_stage` 会再根据 stage contract 检查输出是否存在和非空。如果要求的输出文件不存在或为空，会把 result 改成 failed/retry。([GitHub][5])

所以，严格说：

```text
创意生成的必要产物：stage-08/hypotheses.md
创意生成的增强产物：stage-08/perspectives/、stage-08/novelty_report.json、hitl/idea_workshop.json
```

---

# 18. 失败和 fallback 路径

这个项目的创意生成链路有很多兜底逻辑。

第一，如果 Stage 1、Stage 2、Stage 3、Stage 6、Stage 7、Stage 8 没有 LLM 或 LLM 失败，许多阶段都有模板 fallback。比如 Stage 7 会生成默认 cluster/gap/opportunity，Stage 8 会生成 `_default_hypotheses(topic)`。([GitHub][9])

第二，Stage 4 优先真实 API 检索；如果 API 因限流或错误失败，会 warning 并 fallback 到 LLM 生成候选文献。代码注释明确写了 “Collect literature — prefer real APIs, fallback to LLM”。([GitHub][8])

第三，Stage 5 如果 keyword pre-filter 把所有候选都丢掉，会回退到原始 candidate rows，避免因为过滤过严导致空 shortlist。([GitHub][8])

第四，Stage 8 的多角色 perspective 如果全部失败，会回退到默认 hypotheses，而不是把空 context 送给 LLM 幻觉生成。([GitHub][9])

第五，后续虽然不属于“初次创意生成”，但项目还定义了 rollback：如果 Stage 9 实验设计 gate 被拒绝，会回到 Stage 8 重新生成 hypothesis；如果 Stage 15 research decision 做出 `pivot`，也会回到 Stage 8，最多 pivot 两次。([GitHub][2])

---

# 19. 这套创意生成机制的核心设计思想

它的核心不是“让 LLM 想几个点子”，而是一个分层过滤和收敛系统：

```text
用户 idea
  → 研究目标
  → 子问题
  → 检索策略
  → 真实论文池
  → 严格筛选
  → 知识卡片
  → 文献综合
  → 研究缺口
  → 多角色假设生成
  → 合成最终 hypotheses
  → 人类指导修正
  → 新颖性风险检查
```

最值得注意的是三个设计点。

第一，**grounding 很重**。创意生成之前已经有 candidates、shortlist、cards 和 synthesis，因此 Stage 8 的假设理论上应该来自文献 gap，而不是模型凭感觉脑补。

第二，**发散和收敛分离**。Innovator 负责大胆，Pragmatist 负责可执行，Contrarian 负责批判，然后 `_synthesize_perspectives` 再收敛成最终 hypotheses。([GitHub][9])

第三，**创意必须可证伪**。默认 prompt 和角色 prompt 都反复要求 measurable prediction、failure condition、metric threshold，这使得输出能直接进入 Stage 9 的实验设计，而不是停留在“有趣想法”层面。([GitHub][6])

---

## 一句话总结

AutoResearchClaw 从最开始到完成创意生成，完整走的是：**topic 规格化 → 问题拆解 → 检索策略 → 真实文献收集 → 文献筛选 → 知识卡片 → 缺口综合 → 多角色假设生成 → 人类反馈修正 → 新颖性检查**。最终的“创意”不是普通 idea list，而是写入 `stage-08/hypotheses.md` 的一组**有依据、可测试、可证伪、带失败条件的研究假设**。

[1]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/README.md?utm_source=chatgpt.com "AutoResearchClaw/README.md at main - GitHub"
[2]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/pipeline/stages.py "AutoResearchClaw/researchclaw/pipeline/stages.py at main · aiming-lab/AutoResearchClaw · GitHub"
[3]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/cli.py "AutoResearchClaw/researchclaw/cli.py at main · aiming-lab/AutoResearchClaw · GitHub"
[4]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/pipeline/runner.py "AutoResearchClaw/researchclaw/pipeline/runner.py at main · aiming-lab/AutoResearchClaw · GitHub"
[5]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/pipeline/executor.py "AutoResearchClaw/researchclaw/pipeline/executor.py at main · aiming-lab/AutoResearchClaw · GitHub"
[6]: https://raw.githubusercontent.com/aiming-lab/AutoResearchClaw/main/prompts.default.yaml "raw.githubusercontent.com"
[7]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/pipeline/stage_impls/_topic.py?utm_source=chatgpt.com "AutoResearchClaw/researchclaw/pipeline/stage_impls/_topic.py ... - GitHub"
[8]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/pipeline/stage_impls/_literature.py "AutoResearchClaw/researchclaw/pipeline/stage_impls/_literature.py at main · aiming-lab/AutoResearchClaw · GitHub"
[9]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/pipeline/stage_impls/_synthesis.py "AutoResearchClaw/researchclaw/pipeline/stage_impls/_synthesis.py at main · aiming-lab/AutoResearchClaw · GitHub"
[10]: https://github.com/aiming-lab/AutoResearchClaw/blob/main/researchclaw/prompts.py "AutoResearchClaw/researchclaw/prompts.py at main · aiming-lab/AutoResearchClaw · GitHub"
[11]: https://raw.githubusercontent.com/aiming-lab/AutoResearchClaw/main/researchclaw/hitl/workshops/idea.py "raw.githubusercontent.com"
[12]: https://raw.githubusercontent.com/aiming-lab/AutoResearchClaw/main/researchclaw/literature/novelty.py "raw.githubusercontent.com"
