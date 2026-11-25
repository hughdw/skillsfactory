# Workbench

`workbench/` 保存 skill 的权威版本及其创建、迭代过程材料。每个新 skill 使用一个独立工作区，以免被其他 skill 的上下文干扰。

## 权威来源与派生副本

- 已纳入工作台维护的 skill，以对应的 `workbench/<skill-name>/` 工作区为唯一权威来源。创建、编辑和删除这些 skill 时，只操作对应工作区中的文件。
- `skills/<skill-name>/` 与 `.agents/skills/<skill-name>/` 只可作为派生副本，不得直接创建、编辑或删除。
- 将权威版本同步到派生目录属于独立操作，必须由用户明确授权并通过约定的同步流程执行；普通的 skill 创建、编辑或验收不隐含同步授权。
- 派生副本与工作台不一致时，以 `workbench/` 为准，不得通过反向修改工作台来迁就派生副本。

同步入口为 `python3 scripts/skills_factory.py sync <技能名...>`（从仓库根目录运行的示例）。默认只预览，显式传入 `--apply` 才执行；`--all` 可选择全部标准发布包。该命令目前仅同步到 `skills/`，不更新 `.agents/skills/`；具体规则见 [CLI 使用说明](../docs/skills-factory-cli.md)。派生副本不在普通维护中手工修补，单独明确授权的调整除外。

对于尚无对应标准工作区的存量技能，应先经用户确认其源码来源，再将源码纳入 `workbench/<skill-name>/drafts/<skill-name>/`，之后按同一权威来源约定维护。

## 创建隔离工作区

```bash
cp -R workbench/_template workbench/<skill-name>
```

随后在 `workbench/<skill-name>/BRIEF.md` 填写目标、边界、允许使用的上下文和验收标准，并在该目录启动独立 Agent 任务。

skill 的 `SKILL.md` 和配套资源放在工作区的 `drafts/<skill-name>/`；参考资料、测试材料与过程记录分别放在 `references/`、`fixtures/`、`notes/`。验收后，权威版本仍保留在工作区；如需生成或更新派生副本，另行取得用户的明确同步授权。

模板中的 `AGENTS.md` 默认禁止读取或复用其他 skill，除非 `BRIEF.md` 明确列出允许的来源。

## 编写与验收约定

- 技能主体使用任务导向的描述，不默认限定执行它的 Agent；确有平台或工具依赖时，在 `BRIEF.md` 和技能说明中明确。
- 在 `BRIEF.md` 中区分通用主体与可选平台适配文件，并分别列出通用验收条件和适用平台的专用检查。
- 脚本路径以当前加载的 skill 根目录为基准，避免写死 `.agents/skills/` 等安装目录。命令示例使用 `<skill-root>` 时，应明确它指向当前技能所在目录。
- 通用验收至少检查 `SKILL.md` 的名称与描述、引用资源是否存在、脚本命令能否按说明执行，以及任务行为是否满足简报；脚本应有对应的行为测试。通用验收不依赖某个平台内置的技能或校验器。
