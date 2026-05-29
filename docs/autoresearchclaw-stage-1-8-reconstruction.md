# AutoResearchClaw Stage 1-8 代码解构文档

本文档基于 AutoResearchClaw 当前代码对 Stage 1-8 的执行逻辑做重新解构，覆盖 Phase A、B、C 每一步的职责、输入、输出、实际步骤、兜底行为和验收标准。本文档本身是独立说明，不要求读者依赖原仓库文件才能理解流程。

## 总览

AutoResearchClaw 的前 8 个 Stage 被组织为 3 个 Phase：

| Phase | Stage | 名称 | 核心目标 |
|---|---:|---|---|
| Phase A: Research Scoping | 1 | TOPIC_INIT | 将用户主题转化为 SMART 研究目标，并记录硬件环境 |
| Phase A: Research Scoping | 2 | PROBLEM_DECOMPOSE | 将目标拆解为优先级明确的子问题和风险 |
| Phase B: Literature Discovery | 3 | SEARCH_STRATEGY | 生成可执行的文献检索计划、数据源清单和查询词 |
| Phase B: Literature Discovery | 4 | LITERATURE_COLLECT | 通过学术 API、种子文献、Web 搜索或兜底方式收集候选论文 |
| Phase B: Literature Discovery | 5 | LITERATURE_SCREEN | 对候选论文做领域相关性和质量筛选，输出 shortlist |
| Phase B: Literature Discovery | 6 | KNOWLEDGE_EXTRACT | 将 shortlist 转为结构化知识卡片 |
| Phase C: Knowledge Synthesis | 7 | SYNTHESIS | 汇总知识卡片，形成主题簇、共识、矛盾和研究空白 |
| Phase C: Knowledge Synthesis | 8 | HYPOTHESIS_GEN | 基于综合结果生成可证伪假设，并做非阻塞新颖性检查 |

关键跨阶段数据流：

```text
research.topic
  -> stage-01/goal.md + hardware_profile.json
  -> stage-02/problem_tree.md
  -> stage-03/search_plan.yaml + sources.json + queries.json
  -> stage-04/candidates.jsonl + references.bib + search_meta.json
  -> stage-05/shortlist.jsonl
  -> stage-06/cards/*.md
  -> stage-07/synthesis.md
  -> stage-08/hypotheses.md + optional novelty_report.json
```

## Phase A: Research Scoping

Phase A 的作用是把用户给出的宽泛主题变成后续阶段可执行的研究问题。它不做文献搜索，也不生成实验设计；它负责约束问题边界。

### Stage 1: TOPIC_INIT

职责：

- 读取配置中的研究主题和领域。
- 生成 SMART 格式研究目标。
- 检测本地或远程硬件环境，供后续实验规划使用。
- 在 sandbox GPU 场景下尝试确认 PyTorch 可用性。

输入：

- `research.topic`：用户研究主题。
- `research.domains`：可选领域标签；为空时视为 general。
- `project.name`：项目名。
- `research.quality_threshold`：质量阈值。
- `research.daily_paper_count`：每日论文目标数量，用于默认约束说明。
- `experiment.mode`：影响硬件检测路径，例如 `ssh_remote` 会尝试远程硬件检测。
- 如果有 LLM，则使用 LLM prompt 生成目标；没有 LLM 时使用模板兜底。

输出：

- `goal.md`
- `hardware_profile.json`

实际步骤：

1. 从配置读取主题、领域、项目名和质量阈值。
2. 优先运行固定硬件检测脚本，生成 `hardware_profile.json`。独立 Skill 版本中的脚本位于 `skills/phase-a-research-scoping/scripts/detect_hardware.py`，会检测 OS、Python、CPU、内存和 GPU。
3. 如果脚本执行失败，或没有生成有效 `hardware_profile.json`，Agent 应使用可用的系统命令、运行时信息或用户提供的环境约束做兜底；仍无法确定的字段必须写为 unknown 或 null，不能假设 GPU、CUDA、内存大小或 OS。
4. 若 LLM 可用，调用研究规划 prompt。独立 Skill 版本要求 `goal.md` 必须包含 Topic、Novel Angle、Scope、SMART Goal、Constraints、Success Criteria、Generated。
5. 若 LLM 不可用，生成模板化 `goal.md`，仍必须包含上述 7 个顶层部分。
6. 写入 `goal.md`，并在其中总结硬件检测结果对可行性的影响。
7. 在原始 AutoResearchClaw 代码中，还会按实验模式检测硬件；`ssh_remote` 使用远程配置，否则检测本地 GPU、MPS 或 CPU。
8. 原始代码会将硬件信息序列化为 `hardware_profile.json`。
9. 如果检测到 GPU 且实验模式为 sandbox，原始代码会检查指定 Python 环境是否具备 PyTorch 支持；失败只记录警告，不阻断 Stage。

验收标准：

- `goal.md` 必须是可读的研究目标文档。
- `goal.md` 必须包含 Topic、Novel Angle、Scope、SMART Goal、Constraints、Success Criteria、Generated。
- Novel Angle 必须说明未被充分研究的具体方面、为何及时、与标准方法的区别。
- Scope 必须足够聚焦于单篇论文。
- Constraints 必须包含计算预算、可用工具和数据访问限制。
- Success Criteria 必须描述使结果可发表的具体成果。
- `hardware_profile.json` 必须存在，并记录后续实验阶段可能需要的硬件能力。独立 Skill 版本要求顶层包含 `has_gpu`、`gpu_type`、`gpu_name`、`vram_mb`、`tier`、`warning`，其中 `gpu_type` 为 `cuda`、`mps` 或 `cpu`，`tier` 为 `high`、`limited` 或 `cpu_only`。
- 如果硬件检测失败，`goal.md` 必须记录失败原因、兜底方式和未知字段。

兜底行为：

- 无 LLM 时用模板生成目标。
- PyTorch 不可用只警告，不导致 Stage 失败。

主要风险：

- 主题过宽会导致后续检索和假设生成发散。
- `goal.md` 如果没有可测量结果，Stage 8 和 Stage 9 会难以生成可执行假设和实验计划。
- 硬件检测只是环境快照，不等于后续依赖一定可安装或可运行。

### Stage 2: PROBLEM_DECOMPOSE

职责：

- 读取 Stage 1 的 `goal.md`。
- 将目标拆为至少 4 个优先级子问题。
- 输出风险、优先级和后续研究路径。
- 可选地对主题质量做非阻塞评分。

输入：

- `goal.md`
- `research.topic`
- LLM 可用性。

输出：

- `problem_tree.md`
- 可选 `topic_evaluation.json`

实际步骤：

1. 查找并读取之前阶段产生的 `goal.md`。
2. 若 LLM 可用，调用研究策略 prompt，要求输出 Source、Sub-questions、Priority Ranking、Risks。
3. 独立 Skill 版本要求 `problem_tree.md` 必须包含 Source、Sub-questions、Priority Ranking、Risks 四个顶层部分，其中 Source 来自 `goal.md` 的主题上下文，Sub-questions 至少 4 个且有优先级，Risks 包含潜在风险评估。
4. 若 LLM 不可用，使用模板生成问题树，默认包括当前 SOTA、方法空白、可测试假设、数据集指标、失败模式等子问题。
5. 写入 `problem_tree.md`。
6. 若 LLM 可用，额外执行主题质量预评估：按 novelty、specificity、feasibility 和 overall 给 1-10 分，并在低分时记录改题建议。
7. 如果评估成功，写入 `topic_evaluation.json`；如果失败则跳过，不阻断流程。

验收标准：

- `problem_tree.md` 至少包含 3 个优先级子问题；实际 prompt 要求至少 4 个。
- 独立 Skill 版本要求 `problem_tree.md` 包含 Source、Sub-questions、Priority Ranking、Risks。
- Source 必须源自 `goal.md` 的主题上下文。
- 子问题应能导出后续检索词、证据需求或实验变量。
- 风险应包括歧义、数据集泄漏、指标错配等可能影响研究有效性的因素。

兜底行为：

- 无 LLM 时使用模板问题树。
- 主题质量评估失败不阻断 Stage。

主要风险：

- 子问题如果只是主题标签，Stage 3 的查询词会贫乏。
- 如果风险没有写清，后续会把不可行主题推进到实验阶段。

## Phase B: Literature Discovery

Phase B 的作用是把问题树转成可审计的文献证据链。它不是简单“搜索论文”，而是生成查询计划、实际收集、筛选、再提取证据卡。

### Stage 3: SEARCH_STRATEGY

职责：

- 将 `problem_tree.md` 和研究主题转成检索策略。
- 生成搜索计划、数据源清单和清洗后的查询词列表。
- 对长查询做关键词压缩，避免把整段题目直接提交给学术搜索 API。

输入：

- `problem_tree.md`
- `research.topic`
- `openclaw_bridge.use_web_fetch`
- LLM 可用性。

输出：

- `search_plan.yaml`
- `sources.json`
- `queries.json`

独立 Skill 脚本：

```bash
python scripts/03_build_search_strategy.py --problem-tree problem_tree.md --output-dir .
```

实际步骤：

1. 读取 `problem_tree.md`。
2. 若 LLM 可用，调用检索策略 prompt，要求返回 JSON，包含 `search_plan_yaml` 和 `sources`。
3. 尝试从 `search_plan_yaml` 中解析 YAML，形成内部 `plan`。
4. 如果 LLM 输出不可解析，构造 fallback plan：
   - `keyword_core`：核心关键词检索。
   - `backward_forward_citation`：引用追踪策略。
   - 默认来源包括 arXiv、Semantic Scholar、OpenReview、Google Scholar 等。
   - 默认过滤包括最小年份 2020、英语、优先同行评审。
5. 如果没有有效 sources，生成默认来源清单：arXiv 和 Semantic Scholar。
6. 如果配置允许 Web fetch，则尝试访问每个 source URL，并记录 verified、unreachable 或 unknown。
7. 写入 `search_plan.yaml` 和 `sources.json`。
8. 从 search plan 中抽取所有 query，并读取 `filters.min_year`。
9. 对过长查询做缩短：去停用词，保留 3-6 个关键词，保留 benchmark、survey、seminal、state of the art 等后缀。
10. 对查询去重；如果少于 5 个唯一查询，则从主题关键词补充 survey、benchmark、comparison、deep learning 等变体，最多扩展到约 8 个。
11. 写入 `queries.json`，包含 `queries` 和 `year_min`。

验收标准：

- 至少 2 个搜索策略；实际 LLM prompt 要求至少 3 个策略、至少 8 个总查询。
- 查询词短而多样，覆盖核心主题、相关方法、基准、理论基础和应用。
- `sources.json` 中每个 source 有 id、name、type、url、status、query、verified_at 等信息。

兜底行为：

- LLM 失败或输出不可解析时，自动生成 fallback search plan。
- 来源不可访问只记录状态，不阻断 Stage。
- 查询太少时自动补充关键词变体。

主要风险：

- 查询过长会降低学术 API 命中率。
- 单一查询策略会导致候选论文偏窄。
- `min_year` 默认偏向较新文献，可能遗漏经典基础论文，Stage 4 会尝试用 seed library 补充。

### Stage 4: LITERATURE_COLLECT

职责：

- 使用 Stage 3 查询词收集候选论文。
- 优先使用真实学术 API。
- 注入基础/经典论文。
- 可选使用 Web 搜索和 Scholar 增强。
- 生成候选论文 JSONL、BibTeX 和检索元数据。

输入：

- `queries.json`
- `search_plan.yaml`
- `research.topic`
- `research.daily_paper_count`
- `llm.s2_api_key`
- `web_search` 配置。
- LLM 可用性。

输出：

- `candidates.jsonl`
- `search_meta.json`
- 可能输出 `references.bib`
- 可能输出 `web_context.md`
- 可能输出 `web_search_result.json`

独立 Skill 脚本：

```bash
python scripts/04_collect_literature.py --search-plan search_plan.yaml --queries queries.json --output-dir .
```

离线或网络不可用测试时可加 `--offline`，脚本会生成明确标记的 placeholder candidates；这些条目只用于流程连续性，不能当成真实文献证据。

实际步骤：

1. 读取 `queries.json`；如果不存在，则使用研究主题作为默认 query，`year_min` 默认为 2020。
2. 扩展查询词，提高召回覆盖。
3. 优先调用多源学术搜索：OpenAlex、Semantic Scholar、arXiv。
4. 将论文对象转为普通字典，补充 `collected_at`，加入 candidates。
5. 同时把论文转为 BibTeX entries。
6. 统计不同来源的命中数量。
7. 如果真实搜索失败，记录 rate-limit 或 search failure 警告，但继续后续兜底。
8. 尝试从内置 seed library 注入 foundational/seminal papers；按标题去重。
9. 如果仍然没有 candidates 且 LLM 可用，读取 `search_plan.yaml`，调用 literature mining prompt，让 LLM 生成至少 20 个候选条目。
10. 如果启用 Web Search，则调用 WebSearchAgent：
    - 加入 scholar papers。
    - 保存网页、Scholar、爬取和 PDF 抽取上下文。
    - 写入 `web_context.md` 和 `web_search_result.json`。
11. 如果所有方式都没有 candidates，则生成 placeholder papers，数量至少为 20 或 `daily_paper_count`。
12. 写入 `candidates.jsonl`。
13. 如果没有 BibTeX 但 candidates 中有非 placeholder 条目，则根据作者、年份、标题和 URL 生成 fallback BibTeX。
14. 写入 `references.bib`。
15. 写入 `search_meta.json`，记录是否真实搜索成功、查询词、年份下限、候选数、BibTeX 数量和时间戳。

候选论文字段：

- `id`
- `title`
- `source`
- `url`
- `year`
- `abstract`
- `authors`
- `cite_key`
- `venue`
- `collected_at`
- 其他来源特定字段。

验收标准：

- `candidates.jsonl` 存在且非空。
- 候选条目应有足够 metadata 支持筛选和引用。
- `search_meta.json` 能说明文献收集是否来自真实搜索、fallback 或 placeholder。

兜底行为：

- 真实 API 失败时转向 seed library、LLM fallback、Web Search 或 placeholder。
- BibTeX 缺失时由候选 metadata 自动生成。
- placeholder 会被标记 `is_placeholder: true`，不应被当成真实文献证据。

主要风险：

- LLM 生成候选可能产生虚假文献，因此后续 Citation Verify 和 Stage 5 筛选很关键。
- Placeholder 只保证流程不中断，不代表证据有效。
- Web Search 增强失败不会中断主流程。

### Stage 5: LITERATURE_SCREEN

职责：

- 对候选论文做预过滤和 LLM 筛选。
- 形成至少 15 篇左右的 shortlist，以支撑后续 Related Work 和知识综合。
- 这是 gate stage，设计上需要批准后继续。

输入：

- `candidates.jsonl`
- `research.topic`
- `research.domains`
- `research.quality_threshold`
- LLM 可用性。

输出：

- `shortlist.jsonl`

独立 Skill 脚本：

```bash
python scripts/05_screen_literature.py --candidates candidates.jsonl --problem-tree problem_tree.md --output shortlist.jsonl
```

实际步骤：

1. 读取 `candidates.jsonl`。
2. 从研究主题和领域中提取关键词。
3. 对每个候选论文进行 keyword relevance pre-filter：
   - 检查 title 和 abstract 是否至少命中 1 个主题关键词。
   - 命中则保留，并记录 `keyword_overlap`。
   - 未命中则丢弃。
4. 如果预过滤丢光所有条目，则回退到原始 candidates。
5. 为节省 token，截断过长 abstract，并移除 authors 字段。
6. 将候选 JSONL 文本限制在约 30,000 字符内，避免筛选 prompt 爆上下文。
7. 若 LLM 可用，调用严格领域筛选 prompt，要求返回 JSON：
   - `shortlist`
   - 每个条目含 title、cite_key、relevance_score、quality_score、keep_reason。
   - 保留原始 paper_id、doi、arxiv_id、cite_key 等字段。
8. 如果 LLM 没有返回 shortlist，则从过滤后的候选中取前 15 个，并补充模板分数和 keep_reason。
9. 如果 LLM 返回少于 15 个，则从过滤候选中补足到 15 个，避免证据基础过薄。
10. 写入 `shortlist.jsonl`。

验收标准：

- `shortlist.jsonl` 存在。
- 每条 shortlist 应有 relevance score、quality score 或保留理由。
- shortlist 应保留引用和来源字段，方便后续知识卡和 BibTeX 追踪。
- Stage 5 gate 批准后才能继续；若拒绝，逻辑上应回滚到 Stage 4 重新收集。

兜底行为：

- 关键词预过滤过严时回退原始候选。
- LLM 输出为空时模板筛选。
- LLM 输出过少时自动补足到 15。

主要风险：

- 自动补足会提升数量，但可能降低 shortlist 精度。
- 如果 Stage 4 输入是 placeholder，Stage 5 仍可能产生 shortlist，但质量不可用于真实论文。
- 关键词过滤只做粗筛，不能替代人工或 LLM 的领域判断。

### Stage 6: KNOWLEDGE_EXTRACT

职责：

- 将 shortlist 中的论文转为结构化知识卡。
- 把 Web 搜索上下文并入抽取 prompt。
- 为 Stage 7 合成提供稳定格式的证据单元。

输入：

- `shortlist.jsonl`
- 可选 `web_context.md`
- LLM 可用性。

输出：

- `cards/` 目录，包含多个 markdown 卡片。

独立 Skill 脚本：

```bash
python scripts/06_extract_knowledge_cards.py --shortlist shortlist.jsonl --cards-dir cards
```

如果存在 `web_context.md`，应加 `--web-context web_context.md`。

实际步骤：

1. 读取 `shortlist.jsonl`。
2. 如果 Stage 4 有 `web_context.md`，截取前约 10,000 字符并附加到 shortlist 上下文。
3. 创建 `cards/` 目录。
4. 若 LLM 可用，调用 evidence card 抽取 prompt，要求返回 JSON：
   - `cards`
   - 每张卡含 card_id、title、cite_key、problem、method、data、metrics、findings、limitations、citation。
   - 如果输入有 cite_key，必须原样保留。
5. 若 LLM 不可用或输出为空，从 shortlist 前 6 篇生成模板卡片。
6. 每张卡写成一个 markdown 文件，文件名来自安全化后的 `card_id`。
7. 卡片按固定小节写入：Cite Key、Problem、Method、Data、Metrics、Findings、Limitations、Citation。

验收标准：

- `cards/` 目录存在。
- 每张知识卡是可读 markdown。
- 每张卡应尽量保留 citation 和 cite_key。
- 卡片必须包含方法、数据、指标、发现、限制等足以支持 synthesis 的字段。

兜底行为：

- LLM 失败时用 shortlist 前 6 篇生成模板卡。
- Web context 缺失不影响知识抽取。

主要风险：

- 模板卡不能提供真实证据，只能保证下游 Stage 不断流。
- 如果 cite_key 未保留，后续论文写作和引用追踪会变弱。

## Phase C: Knowledge Synthesis

Phase C 的作用是把分散的知识卡转为研究判断：先综合，再提出可证伪假设。它是文献证据和实验设计之间的桥梁。

### Stage 7: SYNTHESIS

职责：

- 读取 Stage 6 的知识卡。
- 汇总为主题簇、研究空白和优先机会。
- 生成 `synthesis.md`。

输入：

- `cards/`
- `research.topic`
- LLM 可用性。

输出：

- `synthesis.md`

实际步骤：

1. 查找并读取 `cards/` 目录。
2. 按文件名排序，最多读取前 24 张 markdown 卡片。
3. 将卡片拼接为 `cards_context`。
4. 若 LLM 可用，调用 synthesis prompt，要求输出 markdown：
   - Cluster Overview
   - Cluster 1..N
   - Gap 1..N
   - Prioritized Opportunities
5. 若 LLM 不可用，输出模板 synthesis，默认包括表示方法、训练策略、评估鲁棒性等簇，以及 benchmark protocol 和 distribution shift 相关 gap。
6. 写入 `synthesis.md`。

验收标准：

- `synthesis.md` 必须包含 topic clusters。
- 至少识别 2 个 research gaps。
- Prioritized Opportunities 应能导向 Stage 8 假设生成。

兜底行为：

- 无 LLM 时使用模板 synthesis。
- 卡片读取数量上限为 24，避免 prompt 过大。

主要风险：

- 如果 Stage 6 卡片是模板或弱证据，Stage 7 会产生泛化综合。
- 只读取前 24 张卡可能遗漏长尾证据，因此 Stage 6 的排序很重要。

### Stage 8: HYPOTHESIS_GEN

职责：

- 从 `synthesis.md` 生成至少 2 个可证伪假设。
- 使用多视角 debate 生成候选观点，再综合为最终 hypotheses。
- 可读取 human-in-the-loop guidance 进一步修订。
- 做非阻塞 novelty check。

输入：

- `synthesis.md`
- `research.topic`
- 可选 `candidates.jsonl`
- 可选 `hitl_guidance.md`
- LLM 可用性。

输出：

- `hypotheses.md`
- 可选 `perspectives/` 目录
- 可选 `novelty_report.json`

实际步骤：

1. 读取 `synthesis.md`。
2. 若 LLM 可用，从 prompt manager 取得当前领域的 hypothesis debate roles。例如 ML 场景可能是 innovator、pragmatist、contrarian；HEP 场景可能是 theorist、phenomenologist、experimentalist。
3. 为每个角色生成一个 perspective，并保存到 `perspectives/`。
4. 如果所有 perspective 生成失败，使用默认 hypotheses。
5. 如果有 perspectives，则调用 synthesis prompt 将多视角观点合成为最终 `hypotheses.md`。
6. 若无 LLM，则直接使用默认 hypotheses。
7. 如果当前 stage 目录存在 `hitl_guidance.md` 且 LLM 可用，则用人工指导再次修订 hypotheses。
8. 尝试保存 idea workshop 数据；失败不阻断。
9. 写入 `hypotheses.md`。
10. 非阻塞执行 novelty check：
    - 读取 `candidates.jsonl`。
    - 将已见论文和假设文本传入 novelty checker。
    - 写入 `novelty_report.json`。
    - 失败只记录警告，不阻断 Stage。

验收标准：

- `hypotheses.md` 至少包含 2 个可证伪假设。
- 每个假设应有 rationale、measurable prediction 和 failure condition。
- 假设应能直接供 Stage 9 生成实验计划。

兜底行为：

- 多视角 debate 全失败时使用默认假设。
- novelty check 失败不阻断。
- idea workshop 保存失败不阻断。

主要风险：

- 假设如果缺少可测变量、失败条件或对照条件，Stage 9 会生成弱实验设计。
- novelty check 是辅助信号，不是硬 gate。
- HITL guidance 只在文件存在且 LLM 可用时生效。

## 前 8 阶段的设计模式总结

### 1. 每个 Stage 都有机器可追踪产物

前 8 阶段不是只在上下文里传递文字，而是持续落盘：

- Markdown：`goal.md`、`problem_tree.md`、`synthesis.md`、`hypotheses.md`
- YAML：`search_plan.yaml`
- JSON：`sources.json`、`queries.json`、`search_meta.json`
- JSONL：`candidates.jsonl`、`shortlist.jsonl`
- 目录：`cards/`、`perspectives/`

### 2. LLM 优先，模板和程序兜底

Stage 1-8 多数支持 LLM 生成，但代码会在 LLM 不可用、输出不可解析或外部 API 失败时生成 fallback 产物，以保证 pipeline 能继续。

### 3. Stage 5 是关键质量 gate

Stage 5 的输出决定后续文献证据质量。虽然代码会补足 shortlist 数量，但真实研究质量仍依赖候选文献是否可信。

### 4. Phase C 是从证据到实验的桥

Stage 7 必须把知识卡综合为研究空白；Stage 8 必须把研究空白转为可证伪假设。若这一步只做摘要，后续实验设计会缺乏方向。

## 独立实现建议

如果要把 Phase A/B/C 写成独立 Skill，不应依赖 AutoResearchClaw 的内部文件路径，而应把以下内容写入 Skill 本体：

- 每个 Phase 包含哪些 Stage。
- 每个 Stage 的输入、输出和验收标准。
- 必须执行的步骤。
- 质量检查。
- 兜底和失败处理。
- 与下游 Stage 的交接要求。

Skill 可以使用相同的产物名称作为接口约定，但不应要求读取 AutoResearchClaw 源码、旧 Skill 或内部 prompt 文件。
