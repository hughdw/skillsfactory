# Workbench

`workbench/` 承载 skill 的开发和维护。每个新 skill 使用一个独立工作区，由 `BRIEF.md` 界定任务和允许使用的上下文，由 `AGENTS.md` 约束后续 Agent 任务。

## 权威来源与派生副本

- 每个已纳入工作台维护的 skill 以对应的工作区为唯一权威来源。创建、编辑和删除 skill 时，写入范围限于对应工作区。
- 权威版本位于工作区的 `drafts/<skill-name>/`。该目录下的 `SKILL.md` 和运行所需的配套资源组成发布包。工作区外围的 `references/`、`fixtures/` 和 `notes/` 分别存放过程参考资料、测试材料和记录。
- `skills/<skill-name>/` 与 `.agents/skills/<skill-name>/` 是派生副本。手工调整派生副本须由用户单独明确授权。
- 验收后，权威版本继续在工作区维护。同步是独立操作，须由用户明确授权，并按照约定流程将选定的派生副本与权威版本对齐。

同步命令、适用范围和安全边界见 [CLI 使用说明](../docs/skills-factory-cli.md)。

对于尚无对应标准工作区的存量技能，应先经用户确认其源码来源，再将源码纳入 `workbench/<skill-name>/drafts/<skill-name>/`，之后按同一权威来源约定维护。

## 创建隔离工作区

从工作台加载 [prepare-skill-workbench](prepare-skill-workbench/drafts/prepare-skill-workbench/SKILL.md)，确认简报、初始化并验证工作区。准备完成后，使用技能给出的交接提示词，在新工作区启动独立 Agent 任务。

## 编写与验收约定

- 技能主体使用任务导向的描述，不默认限定执行它的 Agent；确有平台或工具依赖时，在 `BRIEF.md` 和技能说明中明确。
- 在 `BRIEF.md` 中区分通用主体与可选平台适配文件，并分别列出通用验收条件和适用平台的专用检查。
- 脚本路径以当前加载的 skill 根目录为基准，避免写死 `.agents/skills/` 等安装目录。命令示例使用 `<skill-root>` 时，应明确它指向当前技能所在目录。
- 通用验收至少检查 `SKILL.md` 的名称与描述、引用资源是否存在、脚本命令能否按说明执行，以及任务行为是否满足简报；脚本应有对应的行为测试。通用验收不依赖某个平台内置的技能或校验器。
