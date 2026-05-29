# Claude Skill 制作规范总结

来源：Anthropic PDF《The Complete Guide to Building Skills for Claude》  
原始文件：[The-Complete-Guide-to-Building-Skill-for-Claude.pdf](./The-Complete-Guide-to-Building-Skill-for-Claude.pdf)  
下载地址：https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf

## 1. Skill 是什么

Skill 是一个简单文件夹，用来教 Claude 处理特定任务、流程或领域工作。它适合把重复解释的偏好、步骤、领域知识、工具调用顺序和质量标准固化下来，让 Claude 在相关任务中自动加载并复用。

典型用途：

- 稳定生成某类文档、演示、表格、前端界面或代码资产。
- 自动执行多步骤工作流，例如项目初始化、客户入驻、报告生成。
- 增强 MCP 连接器，让 Claude 不只是“能调用工具”，而是“知道怎样正确调用工具”。

## 2. 标准目录结构

一个 Skill 至少包含 `SKILL.md`：

```text
your-skill-name/
├── SKILL.md
├── scripts/
├── references/
└── assets/
```

目录职责：

- `SKILL.md`：必需。包含 YAML frontmatter 和主体说明。
- `scripts/`：可选。放可执行脚本，适合确定性校验、格式转换、批处理等。
- `references/`：可选。放按需读取的详细文档、API 说明、示例、规则。
- `assets/`：可选。放模板、图片、字体、图标等输出资源。

命名规则：

- Skill 文件必须叫 `SKILL.md`，大小写敏感。
- Skill 文件夹和 `name` 建议一致，使用 kebab-case。
- 不要在 Skill 文件夹内部放 `README.md`；给人看的 README 应放在仓库根目录。

## 3. 渐进披露原则

Skill 设计的核心是 progressive disclosure，即按需要逐层加载上下文：

1. `name` 和 `description`：始终可见，用来判断是否触发 Skill。
2. `SKILL.md` 主体：Claude 判断相关时才加载。
3. 链接文件：`references/`、`scripts/`、`assets/` 中的内容只在需要时读取或使用。

实践建议：

- `SKILL.md` 保持短而关键，避免塞入完整 API 文档或大段背景材料。
- 详细规则、接口说明、长示例放进 `references/`。
- 需要稳定执行的操作优先沉淀为脚本，而不是只靠自然语言。
- 当 Skill 支持多个场景、平台或工具时，在 `SKILL.md` 中只放选择逻辑，把分支细节拆到引用文件。

## 4. YAML Frontmatter 规范

最小格式：

```yaml
---
name: your-skill-name
description: What it does. Use when user asks to do specific tasks.
---
```

必需字段：

- `name`：kebab-case；不能有空格、大写、下划线。
- `description`：必须同时说明“做什么”和“什么时候用”；长度不超过 1024 字符。

可选字段：

- `license`：例如 `MIT`、`Apache-2.0`。
- `compatibility`：说明运行环境、依赖、网络或平台要求。
- `metadata`：自定义元数据，例如作者、版本、关联 MCP server。
- `allowed-tools`：可选，用于限制工具访问范围。

安全限制：

- frontmatter 中不要出现 XML 角括号 `<` 或 `>`。
- 不要使用以 `claude` 或 `anthropic` 开头的 Skill 名称。
- 不要把可执行逻辑写进 YAML；YAML 应只做元数据。

## 5. 写好 `description`

`description` 是触发 Skill 的关键。推荐结构：

```text
[这个 Skill 做什么] + [用户什么时候会需要它] + [关键能力或触发短语]
```

好的描述应具备：

- 明确任务边界。
- 包含用户可能说出的触发词。
- 如果和文件类型相关，写明 `.fig`、`.csv`、`.docx` 等。
- 如果容易误触发，说明不适用范围。

差的描述通常有这些问题：

- 太泛，例如“帮助处理项目”。
- 只写技术实现，没有用户触发场景。
- 没有说明何时使用。
- 范围过大，导致过度触发。

## 6. `SKILL.md` 主体写法

推荐结构：

```markdown
# Skill Name

## Instructions

## Workflow

## Examples

## Troubleshooting
```

主体说明应做到：

- 具体、可执行，避免抽象要求。
- 用编号步骤表达顺序和依赖。
- 对关键校验使用 `CRITICAL`、`Important` 等清晰提示。
- 明确指出何时读取 `references/` 中的文件。
- 明确常见错误、原因和处理方式。

示例原则：

- 给出真实用户请求。
- 写明应该采取的动作。
- 写明成功输出或完成标准。

## 7. 常见 Skill 类型

### 文档和资产创建

用于稳定生成高质量输出，例如文档、PPT、表格、网页、设计稿、代码。

常用技术：

- 内嵌风格指南。
- 使用模板。
- 输出前质量检查。
- 复用 Claude 内置能力。

### 工作流自动化

用于多步骤流程，例如项目规划、报告生成、客户入驻、任务创建。

常用技术：

- 分阶段执行。
- 每步有验证门槛。
- 提供错误处理。
- 支持迭代改进。

### MCP 增强

用于把 MCP 的工具能力包装成稳定流程。

常用技术：

- 明确工具调用顺序。
- 在步骤之间传递数据。
- 加入领域规则。
- 处理认证、连接和 API 错误。

## 8. 典型设计模式

### 顺序编排

适合必须按固定顺序执行的流程。要写清每一步的输入、输出、依赖和失败处理。

### 多 MCP 协调

适合跨 Figma、Drive、Linear、Slack 等多个系统的工作流。要分阶段管理数据传递，并在进入下一阶段前验证结果。

### 迭代优化

适合报告、文案、设计、代码等质量会随反馈改善的任务。要定义质量检查、修复循环和停止条件。

### 上下文感知工具选择

适合同一目标有多个工具路径的情况。要给出决策树、fallback 和选择原因。

### 领域智能

适合财务、合规、医疗、法律、科研等需要专业判断的流程。要把领域规则、审计记录和治理要求写进流程。

## 9. 测试方法

建议覆盖三类测试：

### 触发测试

目标：确保该触发时触发，不该触发时不触发。

测试集应包含：

- 明显相关请求。
- 同义改写请求。
- 不相关请求。
- 容易混淆的邻近请求。

### 功能测试

目标：验证 Skill 能正确完成任务。

检查点：

- 输出是否正确。
- 工具或 API 调用是否成功。
- 错误处理是否生效。
- 边界情况是否覆盖。

### 性能对比

目标：证明 Skill 相比无 Skill 更好。

可比较：

- 工具调用次数。
- token 消耗。
- 来回澄清轮数。
- API 失败次数。
- 输出一致性。

## 10. 迭代信号

欠触发的信号：

- 相关任务中 Skill 没有自动加载。
- 用户需要手动点名 Skill。
- 用户反复询问下一步怎么做。

改进方式：

- 增加更贴近用户表达的触发短语。
- 加入领域关键词。
- 让 `description` 更具体。

过度触发的信号：

- 无关请求也加载 Skill。
- 用户禁用 Skill。
- Skill 范围让人困惑。

改进方式：

- 缩小 `description` 范围。
- 加入不适用场景。
- 把宽泛词替换成具体任务词。

执行不稳定的信号：

- 输出每次差异很大。
- API 或工具调用失败。
- 用户经常纠正 Claude。

改进方式：

- 简化说明。
- 把关键步骤提前。
- 加入明确校验。
- 对确定性逻辑使用脚本。

## 11. MCP Skill 注意事项

MCP 提供工具、数据和连接能力；Skill 提供工作流、顺序、领域知识和最佳实践。

设计 MCP Skill 时应写清：

- 需要哪些 MCP server。
- 每个阶段调用哪些工具。
- 工具参数从哪里来。
- 调用失败时如何诊断。
- 如何验证上一步结果。
- 如何把结果反馈给用户。

常见 MCP 故障排查：

- 确认 MCP server 已连接。
- 检查 API key、OAuth token、权限范围。
- 单独测试 MCP 工具是否可用。
- 确认工具名大小写和文档一致。

## 12. 分发和共享

个人使用：

- 下载 Skill 文件夹。
- 必要时压缩为 zip。
- 在 Claude.ai 的设置中上传并启用。
- 或放入 Claude Code 的 skills 目录。

组织使用：

- 管理员可部署组织级 Skill。
- 适合团队统一流程、模板和质量标准。

开源分发建议：

- 用 GitHub 托管。
- 仓库根目录可以有 README，Skill 文件夹内不要有 README。
- README 面向人类，说明安装、用途、示例和截图。
- 文案应强调结果价值，而不是只描述文件结构。

API 使用：

- 适合应用、自动化管线、生产级 agent 系统。
- 可通过技能管理接口和 Messages API 的容器参数使用。
- 需要关注平台当前的 beta 或工具依赖要求。

## 13. 发布前检查清单

开发前：

- 已定义 2-3 个具体用例。
- 已识别需要的内置工具或 MCP。
- 已规划目录结构。

开发中：

- 文件夹名使用 kebab-case。
- 存在 `SKILL.md`，且大小写正确。
- frontmatter 有 `---` 分隔符。
- `name` 使用 kebab-case。
- `description` 同时说明做什么和何时使用。
- 不含 XML 角括号。
- 指令清晰、可执行。
- 包含错误处理。
- 引用文件路径清楚。

上传前：

- 测试明显相关请求能触发。
- 测试同义改写请求能触发。
- 测试无关请求不触发。
- 功能测试通过。
- 工具集成可用。
- zip 结构正确。

上传后：

- 在真实会话中测试。
- 观察欠触发和过度触发。
- 收集反馈。
- 更新 `description` 和主体说明。
- 在 `metadata` 中维护版本号。

## 14. 最佳实践摘要

- 先从 2-3 个明确用例开始，不要先写大而全的 Skill。
- `description` 决定是否触发，必须认真打磨。
- `SKILL.md` 放核心流程，长文档放 `references/`。
- 可确定执行的校验、转换、生成逻辑放 `scripts/`。
- 写步骤时表达输入、动作、输出和失败处理。
- 用真实请求测试触发行为。
- 用基线对比证明 Skill 是否减少沟通、错误和工具调用。
- 把 Skill 当作会持续迭代的工作流文档，而不是一次性说明书。
