# Workbench

`workbench/` 用独立工作区承载 Skill 的开发与维护。每个新 Skill 使用一个工作区，在开始编写前明确任务范围、可用上下文和验收标准。

## 创建隔离工作区

使用 [`prepare-skill-workbench`](prepare-skill-workbench/drafts/prepare-skill-workbench/SKILL.md) 准备新工作区。该技能先确认简报，再从 [`_template/`](_template/) 初始化工作区并验证结果。收到交接提示词后，在新工作区启动独立 Agent 任务，先读其中的 `AGENTS.md` 和 `BRIEF.md`。

## 工作区布局

| 路径 | 用途 |
| --- | --- |
| `AGENTS.md` | 独立任务的读取和写入边界 |
| `BRIEF.md` | 本任务的目标、范围、允许使用的上下文和验收标准 |
| `drafts/<skill-name>/` | Skill 的权威版本，包含 `SKILL.md` 和随包交付的资源 |
| `references/` | 工作区参考材料 |
| `fixtures/` | 工作区验收用例和测试材料 |
| `notes/` | 设计决策与实验记录 |

## 权威来源与派生副本

已纳入工作台的 Skill 只在对应工作区维护。Skill 内容以 `drafts/<skill-name>/` 中的权威版本为准。存量 Skill 尚无标准工作区时，先请用户确认源码来源，再纳入该布局。

`skills/<skill-name>/` 与 `.agents/skills/<skill-name>/` 是派生副本。同步和手工调整均是独立操作，须就本次操作取得用户明确授权。仓库的 `sync` 命令只将选中的发布包同步到 `skills/`，具体用法见 [CLI 使用说明](../docs/skills-factory-cli.md)。

## 编写与验收约定

- 技能主体使用任务导向的描述。确有平台或工具依赖时，在 `BRIEF.md` 和技能说明中明确。
- 在 `BRIEF.md` 中区分通用主体与可选平台适配，并分别列出通用验收和适用平台的专用检查。
- 脚本路径以当前加载的 Skill 根目录为基准。示例使用 `<skill-root>` 时，明确它指向该 `SKILL.md` 所在目录。
- 通用验收至少检查 `SKILL.md` 的名称与描述、引用资源是否存在、脚本命令能否按说明执行，以及任务行为是否满足简报。脚本应有对应的行为测试。通用验收不依赖平台内置的技能或校验器。
