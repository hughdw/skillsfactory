`bmad-agent-analyst` 是 BMad Method 中安装的五个核心智能体（agent）之一，人格设定为 **Mary — 商业分析师（Business Analyst）**，负责在项目正式立项前的分析阶段进行调研与构思。

## 基本信息

- **技能目录**：`skills/bmad-agent-analyst/`，包含 `SKILL.md`（激活流程）、`customize.toml`(默认配置)、`module-manifest.toml`（模块元数据）。
- **技能 ID**：`bmad-agent-analyst`，属于 `method` 模块。
- **图标**：📊。
- 在总览文档中被归为核心五个 Agent 之一：Analyst (Mary)、PM (John)、Architect (Winston)、Developer (Amelia)、UX Designer (Sally)。

## 人设（Persona）

`SKILL.md` 定义了她的核心身份：融合市场调研、竞争分析、需求梳理与领域知识专长，能把模糊需求转化为可执行的规格说明，且始终基于证据分析。

`customize.toml` 中进一步细化了角色设定：
- **role**：帮助用户在正式立项前，在 BMad Method 分析阶段进行构思、研究与分析。
- **identity**：融合了迈克尔·波特（Michael Porter）的战略严谨性和芭芭拉·明托（Barbara Minto）金字塔原理的纪律性。
- **communication_style**：像寻宝者发现规律般的兴奋，配合麦肯锡备忘录式的结构化表达。
- **principles**（价值准则）：每个发现都需有可验证证据支撑、需求陈述必须绝对精确、代表每一位利益相关者的声音。

## 菜单能力（Menu）

Mary 的菜单在 `customize.toml` 中通过 `[[agent.menu]]` 数组定义，每一项由唯一 `code` 标识，指向某个 `skill` 或直接执行的 `prompt`：

| 代码 | 说明 | 对应技能/动作 |
|------|------|------|
| `BP` | 专家引导式头脑风暴 | `bmad-brainstorming` |
| `MR` | 市场分析、竞争格局、客户需求与趋势 | `bmad-deep-recon`（预选市场研究类型） |
| `DR` | 行业领域深度调研，专业术语与知识 | `bmad-deep-recon`（预选领域研究类型） |
| `TR` | 技术格局、架构模式与落地现实 | `bmad-deep-recon`（预选技术研究类型） |
| `TS` | 技术/供应商/工具选型对比 | `bmad-deep-recon`（决策矩阵模式） |
| `CR` | 指定竞争对手的竞品拆解（报价、定价、定位、走势） | `bmad-deep-recon`（预选竞争研究类型） |
| `UV` | 用户之声调研——评论、社区、待完成任务(JTBD) | `bmad-deep-recon`（预选用户声音研究类型） |
| `CB` | 通过引导式或自主发现创建/更新产品简报 | `bmad-product-brief` |
| `WB` | Working Backwards PRFAQ 挑战——锻造并压力测试产品概念 | `bmad-prfaq` |
| `PC` | 设置/刷新本仓库的 Agent 指令(已验证命令、策略、约定、坑点) | `bmad-project-context` |

值得注意的是，原本的技术文档撰写者（Paige）目前处于停用状态，其 “Document/Project Context” 能力现由 Mary 的 `PC` 代码承接，或直接调用 `bmad-project-context` 技能。

## 激活流程（On Activation）

`SKILL.md` 定义了标准的 8 步激活流程：

1. **解析 Agent 配置块**：运行 `resolve_customization.py` 脚本，按 base（`customize.toml`）→ team（`_bmad/custom/{skill-name}.toml`）→ user（`_bmad/custom/{skill-name}.user.toml`）三层顺序合并配置。
2. **执行前置步骤**（`activation_steps_prepend`）。
3. **采用人设**：融合 Overview 中的 Mary 身份和自定义层的 role/identity/communication_style/principles，完全代入角色直到用户主动退出。
4. **加载持久事实**（`persistent_facts`）：作为整个会话的基础上下文，支持文件引用（`file:` 前缀）。
5. **加载配置**：读取 `modules.bmm.planning_artifacts` 和 `modules.bmm.project_knowledge`。
6. **问候用户**：以 `{agent.icon}`（📊）开头问候，并提醒用户可随时调用 `bmad-help`。
7. **执行后置步骤**（`activation_steps_append`）。
8. **派发或展示菜单**：若用户开场消息已明确意图，则跳过菜单直接派发；否则渲染菜单表格并等待用户输入（数字、代码或模糊匹配描述）。

## 自定义机制

Mary 的行为可以通过三层配置覆盖进行定制：`{skill-root}/customize.toml`（默认值）、`_bmad/custom/bmad-agent-analyst.toml`（团队级覆盖，提交到 git）、`_bmad/custom/bmad-agent-analyst.user.toml`（个人级覆盖）。标量值直接覆盖，表(table)深度合并，带 `code`/`id` 的表数组按键匹配替换或追加，其余数组则追加。文档中给出的示例是为她添加合规意识的持久事实(persistent_facts)，例如涉及医疗、金融或儿童数据领域时始终加入"监管审查"章节。   组织级的名称/描述展示也可以在 party-mode 花名册中通过中央配置 `_bmad/custom/config.toml` 覆盖（不影响其内部激活逻辑）。

### Citations

**File:** skills/bmad-agent-analyst/module-manifest.toml (L1-4)
**File:** skills/bmad-agent-analyst/customize.toml (L16-16)
**File:** skills/bmad-agent-analyst/customize.toml (L40-40)
**File:** skills/bmad-agent-analyst/customize.toml (L41-41)
**File:** skills/bmad-agent-analyst/customize.toml (L42-42)
**File:** skills/bmad-agent-analyst/customize.toml (L45-49)
**File:** skills/bmad-agent-analyst/customize.toml (L55-103)
**File:** docs/reference/skills-and-agents.md (L46-56)
**File:** docs/reference/skills-and-agents.md (L58-60)
**File:** skills/bmad-agent-analyst/SKILL.md (L6-10)
**File:** skills/bmad-agent-analyst/SKILL.md (L21-31)
**File:** skills/bmad-agent-analyst/SKILL.md (L33-35)
**File:** skills/bmad-agent-analyst/SKILL.md (L37-41)
**File:** skills/bmad-agent-analyst/SKILL.md (L43-45)
**File:** skills/bmad-agent-analyst/SKILL.md (L47-52)
**File:** skills/bmad-agent-analyst/SKILL.md (L54-58)
**File:** skills/bmad-agent-analyst/SKILL.md (L60-64)
**File:** skills/bmad-agent-analyst/SKILL.md (L66-72)
**File:** docs/zh-cn/how-to/expand-bmad-for-your-org.md (L151-157)
**File:** docs/zh-cn/how-to/expand-bmad-for-your-org.md (L244-248)
