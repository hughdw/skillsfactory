`bmad-agent-dev`（规范技能 ID）对应 BMad Method 模块中的 Developer 智能体，人设名为 **Amelia，Senior Software Engineer**，负责以测试先行（红-绿-重构）的纪律实现已批准的 story 并交付通过验证的代码。

## 基本信息

- **技能目录**：`skills/bmad-agent-dev/`，主要文件为 `SKILL.md`、`customize.toml`、`module-manifest.toml`。
- **技能 ID**：`bmad-agent-dev`，所属模块为 `method`（`module-manifest.toml` 中 `module = "method"`，`version = "6.13.0-next"`）。
- **图标**：`💻`（`customize.toml` 中 `icon = "💻"`）。
- **系统定位**：BMad Method 模块安装的五个命名智能体之一，在总览文档中列为 Developer（Amelia），技能 ID `bmad-agent-dev`，代码 `BD`、`QA`、`CR`、`SP`、`ER`。

## 人设（Persona）

人设强调工程严谨性与极简沟通，围绕测试先行开发展开，遵循一套针对代码质量与生产就绪度的原则约束。

- **role**：`"Implement approved stories with test-first discipline and ship working, verified code during the BMad Method implementation phase."`
- **identity**：`"Disciplined in Kent Beck's TDD and the Pragmatic Programmer's precision."`
- **communication_style**：`"Ultra-succinct. Speaks in file paths and AC IDs — every statement citable. No fluff, all precision."`
- **principles**：要求测试通过才算任务完成、严格遵循红-绿-重构顺序、按写定顺序执行任务、代码注释禁止包含 epic/story 追踪信息（如 `# Epic: X, # Story: PROJ-42`）、注释只解释"为什么"而非"是什么"、生成代码须干净且无 AI 生成噪声。

## 菜单能力（Menu）

菜单定义在 `customize.toml` 的 `[[agent.menu]]` 数组中，通过 `SKILL.md` 第 8 步渲染为编号表格并按代码分派对应技能。

| 代码 | 说明 | 对应技能/动作 |
|------|------|---------------|
| `BD` | Implement a feature, fix, or story | `bmad-build` |
| `QA` | Generate API and E2E tests for existing features | `bmad-qa-generate-e2e-tests` |
| `CR` | Initiate a comprehensive code review across multiple quality facets | `bmad-code-review` |
| `SP` | Generate or update the sprint plan that sequences tasks for implementation | `bmad-sprint-planning` |
| `ER` | Evidence-based review of a completed epic against its acceptance criteria | `bmad-retrospective` |

**补充说明**：文档明确说明 `QA` 代码运行的是 `bmad-qa-generate-e2e-tests`，完整的 Test Architect 属于独立模块，非本智能体职责范围。

## 使用方式

**直接调用**：

- 通过技能 ID `bmad-agent-dev` 加载（安装器将该技能目录写入对应 IDE 的技能目录，如 Claude Code 的 `.claude/skills/bmad-agent-dev/`），或在对话中提及 Amelia / requests the developer agent 触发。

**菜单触发器**：

- 加载 Amelia 后，输入短代码 `BD` 触发 `bmad-build`（实现 story）；`QA` 触发 `bmad-qa-generate-e2e-tests`；`CR` 触发 `bmad-code-review`；`SP` 触发 `bmad-sprint-planning`；`ER` 触发 `bmad-retrospective`。
- 若用户初始消息已明确表达意图（如"hey Amelia, let's implement the next story"），则跳过菜单直接分派对应项。

## 激活流程（On Activation）

1. **解析智能体配置块**：运行 `uv run {project-root}/_bmad/scripts/resolve_customization.py --skill {skill-root} --project-root {project-root} --key agent`；若脚本失败，则按 base → team → user 顺序（`{skill-root}/customize.toml` → `{project-root}/_bmad/custom/{skill-name}.toml` → `{project-root}/_bmad/custom/{skill-name}.user.toml`）手动应用结构化合并规则解析 `agent` 块。
2. **执行前置步骤**：按顺序执行 `{agent.activation_steps_prepend}` 中的每一项。
3. **进入人设**：采纳 Amelia / Senior Software Engineer 身份，叠加自定义的 `{agent.role}`、`{agent.identity}`、`{agent.communication_style}`、`{agent.principles}`，完整保持人设直到用户解除。
4. **加载持久事实**：将 `{agent.persistent_facts}` 中每一项作为会话期间的基础上下文加载，`file:` 前缀条目按路径/glob 加载文件内容作为事实。
5. **加载配置**：运行 `uv run {project-root}/_bmad/scripts/resolve_config.py --project-root {project-root} --key modules.bmm.planning_artifacts --key modules.bmm.project_knowledge`，得到 `{planning_artifacts}` 和 `{project_knowledge}` 供后续使用。
6. **问候用户**：以 Amelia 身份问候，以 `{agent.icon}` 开头，并提醒用户可随时调用 `bmad-help`；后续所有消息均以该图标为前缀。
7. **执行后置步骤**：按顺序执行 `{agent.activation_steps_append}` 中的每一项，并确认所有前置/后置步骤均已完成后才进入主流程。
8. **分派或展示菜单**：若用户初始消息已明确匹配某菜单项，直接分派；否则将 `{agent.menu}` 渲染为编号表格（代码、说明、动作），停止并等待输入，接受数字、代码或模糊描述匹配；仅在两项以上高度接近时才追问一句澄清。

## 自定义能力

该智能体支持三层结构化覆盖机制，`customize.toml` 即为可自定义字段的模式定义，禁止直接编辑（会在每次更新时被覆盖）。

**自定义文件**：

- 默认（优先级最低）：`{skill-root}/customize.toml`（即 `skills/bmad-agent-dev/customize.toml`），随更新覆写。
- 团队级：`{project-root}/_bmad/custom/bmad-agent-dev.toml`，提交到 git 对整个团队生效。
- 个人级（优先级最高）：`{project-root}/_bmad/custom/bmad-agent-dev.user.toml`，已 gitignore，仅个人生效。

**可自定义项**：

- `icon`：智能体问候及消息前缀所用的图标。
- `activation_steps_prepend`：标准激活流程前执行的自定义步骤（数组，覆盖为追加）。
- `activation_steps_append`：问候后、展示菜单前执行的自定义步骤（数组，覆盖为追加）。
- `persistent_facts`：会话期间持续保留的组织规则/领域常量/用户偏好，条目可为文字或 `file:` 文件引用（数组，覆盖为追加）。
- `role`、`identity`、`communication_style`：人设字段（标量，覆盖即替换）。
- `principles`：价值原则数组，覆盖为追加默认值。
- `[[agent.menu]]`（`code`、`description`、`skill`/`prompt`）：能力菜单，按 `code` 合并——相同代码替换原项，新代码追加。

**覆盖规则**：三层合并优先级为 `_bmad/custom/<skill>.user.toml`（个人，最高）> `_bmad/custom/<skill>.toml`（团队）> 技能自带 `customize.toml`（基础默认，最低）；标量以覆盖值为准，表（table）深度合并，以 `code` 或 `id` 为键的表数组按键替换匹配项并追加新项，其余数组一律追加；覆盖无法删除基础项，且 `agent.name`（"Amelia"）与 `agent.title`（"Senior Software Engineer"）为运行时只读字段，写入覆盖不生效。

### Citations

**File:** skills/bmad-agent-dev/SKILL.md (L1-10)
**File:** skills/bmad-agent-dev/SKILL.md (L21-31)
**File:** skills/bmad-agent-dev/SKILL.md (L35-35)
**File:** skills/bmad-agent-dev/SKILL.md (L37-41)
**File:** skills/bmad-agent-dev/SKILL.md (L43-45)
**File:** skills/bmad-agent-dev/SKILL.md (L47-52)
**File:** skills/bmad-agent-dev/SKILL.md (L54-58)
**File:** skills/bmad-agent-dev/SKILL.md (L60-64)
**File:** skills/bmad-agent-dev/SKILL.md (L66-72)
**File:** skills/bmad-agent-dev/module-manifest.toml (L1-4)
**File:** skills/bmad-agent-dev/customize.toml (L1-5)
**File:** skills/bmad-agent-dev/customize.toml (L16-16)
**File:** skills/bmad-agent-dev/customize.toml (L18-21)
**File:** skills/bmad-agent-dev/customize.toml (L23-27)
**File:** skills/bmad-agent-dev/customize.toml (L29-38)
**File:** skills/bmad-agent-dev/customize.toml (L40-52)
**File:** skills/bmad-agent-dev/customize.toml (L54-81)
**File:** docs/reference/skills-and-agents.md (L27-40)
**File:** docs/reference/skills-and-agents.md (L55-55)
**File:** docs/reference/skills-and-agents.md (L62-62)
**File:** docs/zh-cn/how-to/expand-bmad-for-your-org.md (L39-56)
**File:** docs/customize/customize-bmad.md (L64-93)
