可以把 **Skill** 理解成“给 agent 的可复用工作流包”：一个目录，核心是 `SKILL.md`，里面有元数据和执行说明，也可以带脚本、参考资料、模板等。通用 Agent Skills 标准把流程分成三段：启动时只暴露 `name/description` 做发现；任务匹配后读取完整 `SKILL.md`；执行时再按需读取引用文件或运行脚本。([Agent Skills][1])

## 1. Claude Code 的 Skill 机制

### A. 它从哪里找 Skill

Claude Code 的 Skill 主要来自这些位置：组织/企业级、个人级 `~/.claude/skills/<skill-name>/SKILL.md`、项目级 `.claude/skills/<skill-name>/SKILL.md`、插件级 `<plugin>/skills/<skill-name>/SKILL.md`。如果不同层级出现同名 Skill，官方文档说明优先级是 **enterprise > personal > project**；插件 Skill 使用 `plugin-name:skill-name` 命名空间，所以不会和普通 Skill 冲突。([Claude API Docs][2])

项目级查找不是只看当前目录。Claude Code 会从你启动 Claude 的目录开始，向上查找每一层父目录直到仓库根目录里的 `.claude/skills/`；如果你后来处理更深层子目录里的文件，它还会按需发现那些子目录里的 `.claude/skills/`，这对 monorepo 很重要。`--add-dir` 额外加入的目录里如果有 `.claude/skills/`，也会被自动加载；已存在的 Skill 目录还会被 watch，增删改通常在当前会话内生效。([Claude API Docs][2])

### B. 它怎么决定用哪个 Skill

Claude Code 默认有两种触发方式：你手动输入 `/skill-name`，或者模型根据当前任务和 Skill 的 `description` / `when_to_use` 判断“这个 Skill 相关”。文档明确说，默认情况下 Skill 的描述会进入上下文，完整内容只有在 Skill 被调用时才加载；`description` 和 `when_to_use` 加起来会被截断到 1,536 字符以内，所以描述要把关键触发词放前面。([Claude API Docs][2])

可以通过 frontmatter 控制调用权：`disable-model-invocation: true` 表示只能用户手动 `/name` 调用，模型不会自动触发；`user-invocable: false` 表示不出现在 `/` 菜单里，但模型仍可在相关时调用；`paths` 可以把自动触发限制到匹配的文件路径上。([Claude API Docs][2])

### C. 调用后发生什么

一旦 Skill 被调用，Claude Code 会把渲染后的 `SKILL.md` 内容作为一条消息加入当前会话，并且在本会话后续轮次继续存在；自动压缩上下文时，会保留最近调用 Skill 的前 5,000 token，多个 Skill 合计预算为 25,000 token，较早调用的 Skill 可能在压缩后被丢弃。([Claude API Docs][2])

Claude Code 的 Skill 还支持“动态上下文注入”：`!`command`` 会在 Skill 内容发给 Claude 之前先执行命令，并把输出替换进 prompt。也就是说 Claude 看到的是命令输出后的最终文本，而不是自己再决定是否运行这个命令。这个机制很强，但也需要注意安全；可以通过设置关闭用户/项目/插件 Skill 的 shell 注入执行。([Claude API Docs][2])

复杂任务还可以让 Skill 在隔离的 subagent 里跑：frontmatter 加 `context: fork`，可指定 `agent: Explore`、`Plan` 或自定义 subagent。这样 Skill 内容会成为子代理的任务 prompt，结果再返回主会话。([Claude API Docs][2])

## 2. Codex 的 Skill 机制

### A. 它从哪里找 Skill

Codex 的 Skill 也采用 Agent Skills 标准，一个 Skill 是包含 `SKILL.md` 的目录，`SKILL.md` 必须有 `name` 和 `description`，并可带 `scripts/`、`references/`、`assets/`、`agents/openai.yaml` 等。Codex 的 Skills 可用于 CLI、IDE extension 和 Codex app。([OpenAI Developers][3])

Codex 会从 repository、user、admin、system 四类位置读取 Skill。仓库内，它从当前工作目录往上到 repo root 扫描每层的 `.agents/skills`；个人级是 `$HOME/.agents/skills`；机器/容器级是 `/etc/codex/skills`；系统级是 OpenAI 随 Codex 捆绑的 Skills。Codex 支持 symlinked skill folders；如果两个 Skill 同名，官方文档说不会合并，两个都可能出现在选择器中。([OpenAI Developers][3])

### B. 它怎么决定用哪个 Skill

Codex 也有显式和隐式两种调用方式。显式调用是在 prompt 中直接提到 Skill；在 CLI/IDE 里可以运行 `/skills` 或输入 `$` 来 mention 某个 Skill。隐式调用则是 Codex 根据任务和 Skill 的 `description` 匹配后自己选择。官方文档强调，隐式匹配依赖 `description`，所以描述要简短、边界清楚，并把关键用例和触发词前置。([OpenAI Developers][3])

Codex 的“发现”也采用渐进披露：一开始只把每个 Skill 的 `name`、`description`、文件路径放进上下文；当 Codex 决定使用某个 Skill 时，才读取完整 `SKILL.md`。为了不挤占 prompt，初始 Skill 列表有预算限制：约为模型上下文窗口的 2%，或上下文未知时最多 8,000 字符；Skill 很多时会先缩短描述，极大集合里某些 Skill 可能被省略，并显示 warning。([OpenAI Developers][3])

### C. 怎么控制 Codex 是否自动使用

Codex 可以通过 `~/.codex/config.toml` 的 `[[skills.config]]` 按 Skill 的 `SKILL.md` 路径禁用某个 Skill；修改后需要重启 Codex。还可以在 `agents/openai.yaml` 里设置 `policy.allow_implicit_invocation: false`，这样 Codex 不会因为用户 prompt 匹配而自动调用，但显式 `$skill` 调用仍然有效。([OpenAI Developers][3])

## 3. Claude Code 和 Codex 的核心差异

| 维度       | Claude Code                                                                           | Codex                                                                        |
| -------- | ------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Skill 目录 | `.claude/skills/<name>/SKILL.md`、`~/.claude/skills/...`、插件、企业级                        | `.agents/skills/<name>/SKILL.md`、`~/.agents/skills`、`/etc/codex/skills`、系统内置 |
| 显式调用     | `/skill-name`                                                                         | `$skill` / `$` mention，CLI/IDE 可用 `/skills`                                  |
| 自动调用依据   | `description` / `when_to_use`，也可用 `paths` 限制                                          | `description`，可用 `allow_implicit_invocation: false` 禁止隐式调用                   |
| 上下文加载    | 默认 Skill 描述在上下文；完整 `SKILL.md` 只在调用后加载                                                 | 初始 Skill 列表含 name/description/path，有全局预算；选中后才读完整 `SKILL.md`                  |
| 同名处理     | enterprise > personal > project；插件有命名空间                                               | 同名不合并，两个都可能出现在选择器                                                            |
| 额外能力     | `!cmd` 动态注入、`allowed-tools`、`context: fork` subagent、hooks、model/effort 等 frontmatter | `agents/openai.yaml` 可配置 UI、依赖、隐式调用策略；插件是分发单位                                |

这张表里最关键的区别是：**Claude Code 的 Skill 机制更像“命令 + 条件加载的 prompt/workflow + 可选执行环境控制”；Codex 的 Skill 机制更像“标准化 workflow 包 + 初始目录索引 + `$skill`/隐式匹配 + 插件分发”。** 两者都不是每次把所有 Skill 全文塞进上下文，而是先暴露摘要，命中后再加载全文。([Claude API Docs][2])

## 4. Skill 和 CLAUDE.md / AGENTS.md 的区别

不要把 Skill 和项目常驻说明混在一起。Claude Code 明确说它读的是 `CLAUDE.md`，不是 `AGENTS.md`；如果仓库已有 `AGENTS.md`，可以在 `CLAUDE.md` 里 `@AGENTS.md` 导入。Claude Code 的 `CLAUDE.md` 会从当前目录向上查找并在会话开始加载，而 Skill 更适合“任务相关才加载”的流程。([Claude Code][4])

Codex 则会在开始工作前读取 `AGENTS.md`，并按全局 scope、项目 scope、从 repo root 到当前目录的顺序构建指令链；越靠近当前目录的文件越晚进入 prompt，因此能覆盖前面的宽泛指导。Codex 的 `AGENTS.md` 是常驻项目指导，Skill 是可复用、按任务触发的工作流。([OpenAI Developers][5])

## 5. 实操建议

写 Skill 时，把触发条件放在 `description` 最前面，例如“Use when the user asks to migrate a React component to Vue...” 不要写成泛泛的“Helps with frontend work”。Codex 官方也建议 Skill 保持单一职责、优先用说明而不是脚本，除非需要确定性行为或外部工具。([OpenAI Developers][3])

对有副作用的动作，比如 deploy、commit、发 Slack、改数据库，建议在 Claude Code 用 `disable-model-invocation: true`，在 Codex 用 `allow_implicit_invocation: false`，让它只能被显式调用。这样避免 agent 因为“看起来相关”就自动执行高风险流程。([Claude API Docs][2])

一个很好用的判断标准是：**长期、每次都该知道的规则放 CLAUDE.md / AGENTS.md；大而完整、只在特定任务才需要的流程放 Skill；需要分发给别人安装的一组 Skill，在 Codex 里考虑打包成 plugin。** Claude Code 官方也建议，`CLAUDE.md` 里膨胀成多步流程的内容应迁移到 Skill；Codex 文档则把 Skill 定义为 reusable workflow 的 authoring format，plugin 是可安装分发单位。([Claude Code][4])

[1]: https://agentskills.io/ "Agent Skills Overview - Agent Skills"
[2]: https://docs.anthropic.com/en/docs/claude-code/skills "Extend Claude with skills - Claude Code Docs"
[3]: https://developers.openai.com/codex/skills/ "Agent Skills – Codex | OpenAI Developers"
[4]: https://code.claude.com/docs/en/memory "How Claude remembers your project - Claude Code Docs"
[5]: https://developers.openai.com/codex/guides/agents-md "Custom instructions with AGENTS.md – Codex | OpenAI Developers"
