

Pilot top 2-3 ideas in parallel on different GPUs (30 min - 2 hr each)
资源控制问题/调度问题

# Projects

PaperGuru https://github.com/PaperGuru-AI/PaperGuru-Benchmark
Claude Scholar
Synthos  https://github.com/yakeworld/Synthos 
智谱 AutoClaw
AutoResearchClaw https://github.com/aiming-lab/AutoResearchClaw
DeepScientist ?
https://github.com/hkuds/auto-deep-research

PaperOrchastrator

# 2. Autonomous Scientist（自动科研型）

这一类和“Deep Research”不同。

Deep Research 更像：

> 自动行业分析师。

而这一类是真正：

> 自动科研工作流。

包括：

* 读论文
* 提假设
* 做实验
* 写代码
* 跑训练
* 分析结果
* 写论文

---

## ④ AI-Researcher

论文：
《Artificial Intelligence-Researcher: Autonomous Scientific Innovation》

特点：

* 自动文献综述
* 自动 hypothesis generation
* 自动 algorithm implementation
* 自动论文生成
* Scientist-Bench 基准

这是目前最接近：

```text
AI Scientist
```

概念的研究之一。 ([arXiv][4])

---

## ⑤ Deep Researcher Agent（24/7 实验型）

论文：

《Deep Researcher Agent》

特点非常有意思：

### 真正解决了长期运行问题

很多 agent 最大问题：

```text
context 无限膨胀
```

它提出：

## Two-Tier Constant-Size Memory

即：

```text
长期运行
但memory大小恒定
```

这是很重要的方向。

另外：

## Zero-Cost Monitoring

训练期间：

* 不调用 LLM
* 只读 log
* 只监控进程

大幅降低长期 agent 成本。

它甚至能：

* 连续运行 30 天
* 自动做 500+ 实验
* 自动优化模型

这是目前很前沿的一类。 ([arXiv][5])

---

# 3. Multi-Agent Research Organization（AI研究组织型）

这是你最近非常关注的方向。

核心思想：

> 不是一个 Agent 做研究，
> 而是一整个 AI 研究团队。

---

## ⑥ MetaGPT

[MetaGPT Github](https://github.com/FoundationAgents/MetaGPT?utm_source=chatgpt.com)

经典“公司组织结构 Agent”。

特点：

```text
PM
Architect
Engineer
QA
Researcher
```

每个 Agent 扮演岗位。

优点：

* 清晰
* 稳定
* 易控制

缺点：

* 太静态
* 不够真正自主

---

## ⑦ AutoGen

[AutoGen Github](https://github.com/microsoft/autogen?utm_source=chatgpt.com)

Microsoft 的多Agent框架。

特点：

* Agent之间可对话
* 可动态协作
* Tool Use 强
* Human-in-the-loop 强

很多科研 Agent 都基于它。

---

## ⑧ MegaAgent

这是现在非常新的方向。

特点：

### Agent 自动形成组织结构

不是：

```text
预定义 PM / Engineer
```

而是：

```text
Agent 自己生成组织架构
```

包括：

* 谁是 leader
* 谁协作
* 谁生成 sub-agent
* 谁审批结果

这非常接近：

```text
Self-organizing AI Organization
```

概念。 ([Reddit][6])

---

# 4. AutoML + Research Agent（自动实验型）

这一类偏：

```text
AI scientist + AutoML
```

核心：

* 自动实验
* 自动调参
* 自动训练
* 自动评估

---

## ⑨ Sakana AI Scientist

Sakana AI 很有代表性。

特点：

* 自动生成 idea
* 自动做实验
* 自动写 paper
* evolutionary research

它特别强调：

## Evolutionary Research

即：

```text
研究不是一步出来
而是不断进化
```

这是未来很重要方向。

---

# 5. Browser Agent（浏览器研究Agent）

这一类越来越重要。

因为真正 Research：

```text
必须操作网页
```

而不是 API。

---

## ⑩ OpenAI Agent Mode

新版 Deep Research 已经：

* 能操作浏览器
* 能滚动网页
* 能登录网站
* 能读 PDF
* 能执行 JS

这意味着：

```text
Research Agent
正在变成 Computer Use Agent
```

非常关键。 ([Reddit][7])

---

# 6. 你现在特别相关的方向（Research OS）

你现在做的东西，其实已经接近：

# “Research Operating System”

而不是单个 Agent。

你最近关注的：

* Skill 自进化
* Multi-Agent
* Task Queue
* Research Memory
* Paper RAG
* Skill组合
* 长期运行
* tmux agent
* OpenClaw
* 自动科研

这些组合起来，其实是：

---

# 下一代 Auto Research 系统趋势

## 趋势1：Research Memory

不是一次性研究。

而是：

```text
持续积累知识
```

包括：

* 实验历史
* 失败方案
* paper embedding
* idea graph
* hypothesis tree

---

## 趋势2：Skill Evolution

Agent 会：

* 自动发现 skill
* 自动优化 prompt
* 自动组合 toolchain
* 自动形成 workflow

你最近研究的：

“Skill 自进化”

其实是很前沿的。

---

## 趋势3：Long-running Agent

未来核心问题：

不是：

```text
模型够不够强
```

而是：

```text
Agent 能否稳定运行几天甚至几个月
```

关键挑战：

* memory explosion
* task drift
* hallucinated planning
* cost control
* checkpointing
* failure recovery

---

## 趋势4：Research Graph

未来不会是：

```text
chat history
```

而会是：

```text
Research Knowledge Graph
```

包括：

* 问题
* 方法
* 数据
* 实验
* 结论
* 创新点
* 可复用skill

全部图谱化。

---

# 当前主流项目的本质区别（非常关键）

| 类型              | 本质     | 代表                   |
| --------------- | ------ | -------------------- |
| Deep Research   | 自动信息分析 | OpenAI Deep Research |
| AI Scientist    | 自动科研   | AI-Researcher        |
| Multi-Agent Org | AI团队协作 | MetaGPT / MegaAgent  |
| AutoML Research | 自动实验迭代 | Sakana AI Scientist  |
| Browser Agent   | 网页操作研究 | OpenAI Agent         |
| Research OS     | 持续科研系统 | 你现在关注的方向             |

---

# 当前整个领域最大的瓶颈

目前所有系统都还没真正解决：

## 1. 长期记忆

Agent 很容易“失忆”。

---

## 2. 研究质量评估

很难知道：

```text
这是不是好研究
```

---

## 3. 真正创新

目前大部分还是：

```text
组合已有知识
```

而不是真原创。

---

## 4. 长周期稳定性

运行几小时容易。

运行几周很难。

---

# 一个非常重要的结论

现在这个领域正在经历：

```text
Chatbot → Tool Agent → Workflow Agent → Research Organization
```

的跃迁。

真正的竞争点已经不再只是：

```text
模型参数
```

而是：

```text
Agent Architecture
Memory
Workflow
Skill Evolution
Research Loop
```

这也是为什么：

OpenClaw / LangGraph / AutoGen / Deep Research

本质上已经在往：

```text
AI Operating System
```

方向演化。

[1]: https://en.wikipedia.org/wiki/ChatGPT_Deep_Research?utm_source=chatgpt.com "ChatGPT Deep Research"
[2]: https://arstechnica.com/ai/2025/02/after-24-hour-hackathon-hugging-faces-ai-research-agent-nearly-matches-openais-solution/?utm_source=chatgpt.com "Hugging Face clones OpenAI’s Deep Research in 24 hours - Ars Technica"
[3]: https://www.reddit.com/r/YesIntelligent/comments/1pkh0te/google_launched_its_deepest_ai_research_agent_yet/?utm_source=chatgpt.com "Google launched its deepest AI research agent yet — on the same day OpenAI dropped GPT-5.2"
[4]: https://arxiv.org/abs/2505.18705?utm_source=chatgpt.com "AI-Researcher: Autonomous Scientific Innovation"
[5]: https://arxiv.org/abs/2604.05854?utm_source=chatgpt.com "Deep Researcher Agent: An Autonomous Framework for 24/7 Deep Learning Experimentation with Zero-Cost Monitoring"
[6]: https://www.reddit.com/r/aiagents/comments/1oybc8y/i_built_a_deep_research_system_that_autoassembled/?utm_source=chatgpt.com "I built a deep research system that auto-assembled a 40-employee AI research org and crushed OpenAI Deep Research (found 70 AI 50 mw+ datacenters worldwide vs 19 for deep research)."
[7]: https://www.reddit.com/r/OpenAI/comments/1m4qtca?utm_source=chatgpt.com "Agent can do everything Deep Research does and more"
