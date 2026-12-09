# prepare-skill-workbench：任务说明

## 目标

创建一个仓库专用 skill，把新 skill 开发开始前的需求澄清、上下文隔离和工作区初始化变成一致、可验证的流程。它应从一个初步想法推进到 `workbench/<skill-name>/` 及其 `BRIEF.md` 已准备完成，但不开始编写候选 `SKILL.md`。

## 触发场景

- 用户准备在本仓库创建一个新 skill，希望先建立隔离工作区。
- 用户要求初始化 skill workbench、整理创建前提，或先定义 skill 的目标、边界和验收标准。
- 用户给出一个 skill 想法，希望在正式编写之前完成准备工作。

## 输入与预期产出

- 输入：目标 skill 的初步想法，以及可推断或由用户确认的名称、目标、触发场景、输入与产出、范围外事项、允许使用的上下文、验收标准和重要设计决策。
- 输出：`workbench/<skill-name>/` 隔离工作区，其中 `AGENTS.md` 已绑定目标名称，`BRIEF.md` 已填写经用户确认的内容，四个过程目录保持模板结构。
- 附加输出：一段可用于在该目录启动独立 Agent 任务的提示词；只提供文本，不自动创建任务。
- 候选 skill：`drafts/prepare-skill-workbench/SKILL.md`。
- 确定性辅助脚本：`drafts/prepare-skill-workbench/scripts/prepare_workbench.py`。
- 唯一权威版本：`drafts/prepare-skill-workbench/`。
- `../../skills/prepare-skill-workbench/` 与 `../../.agents/skills/prepare-skill-workbench/` 仅可作为经明确授权后从权威版本生成的派生副本。

## 平台与工具依赖

- Agent 平台依赖：无；保持本仓库专用的工作台流程，不限定执行它的 Agent。
- 工具与运行环境：Python 3 和包含 `workbench/` 目录的目标仓库。
- 通用主体：`drafts/prepare-skill-workbench/` 内的 `SKILL.md`、`scripts/prepare_workbench.py` 和 `assets/workbench-template/`。
- 可选平台适配：无。

## 范围外事项

- 不编写目标 skill 的候选 `SKILL.md`，不创建其脚本、参考资料或测试材料。
- 不直接创建、编辑或删除 `skills/<skill-name>/` 与 `.agents/skills/<skill-name>/`，也不执行安装或发布。
- 不把准备、编写、编辑或验收解释为同步派生副本的授权。
- 不自动创建或启动新的 Agent 任务。
- 不自动复制用户材料到 `references/` 或 `fixtures/`。
- 不覆盖或合并已有的 `workbench/<skill-name>/`。
- 流程适用于 SkillsFactory 仓库。

## 允许使用的上下文

- 当前工作区中的文件。
- 用户在本任务中明确提供的文件、要求和已确认决策。
- `../../README.md`：本仓库的 skill 创建约定。
- `../README.md`：隔离工作区流程的事实来源。

以上路径均相对于本 `BRIEF.md` 所在目录。工作区边界模板和任务说明模板均随包放在 `drafts/prepare-skill-workbench/assets/workbench-template/`。维护本技能时，遵循 `../README.md` 的通用编写与验收约定。

## 验收标准

- 在任何写入前，先形成包含关键字段的准备摘要，并取得用户明确确认。
- 对可合理推断的字段给出建议，只询问会实质改变结果的缺失信息。
- 使用脚本完成名称校验、`workbench/` 目录和模板完整性检查、目标冲突检查、模板复制和 `<skill-name>` 占位符替换。
- 名称少于 64 个字符，由小写英文字母或数字组成，可以用单个连字符分隔各段。
- 目标工作区已存在时，脚本失败退出且不修改任何现有文件。
- 初始化失败时不遗留新建的不完整目标工作区。
- 生成的 `AGENTS.md` 不含未替换的 `<skill-name>`；四个过程目录与模板一致。
- `BRIEF.md` 的所有章节都有具体内容，并明确列出允许使用的外部上下文及用途。
- 不读取未被允许的其他 skill 或 workbench 内容，不自动扩张授权边界。
- 完成后报告创建路径、关键边界和独立任务启动提示词，但不自动创建该任务。
- 创建、编辑和删除目标 skill 时只操作 `workbench/<skill-name>/`；派生副本不被直接修改。
- 派生副本的同步必须另行取得用户明确授权，并以工作台权威版本为唯一输入。
- 通用验收检查候选 `SKILL.md` 的名称与描述、脚本引用是否存在，以及脚本命令能否按说明执行；辅助脚本至少验证成功初始化、非法名称和目标冲突三类行为。
- 将发布包复制到目标仓库外，从复制出的包运行初始化脚本。目标仓库仅需提供 `workbench/` 目录，即可生成完整工作区；缺少该目录时失败且不写入。
- 平台专用检查：无。

## 决策记录

- skill 名称采用 `prepare-skill-workbench`。
- 定位为本仓库专用，不做跨仓库通用化；执行 Agent 不限平台。
- 保持默认的自动发现能力，不设置为仅显式调用。
- 写入工作区前必须展示准备摘要并取得用户确认。
- 确定性操作应由脚本负责；当前至少包括名称校验、冲突检测、模板复制和占位符替换。
- 脚本和参考文件按实际需要增加，不预先限制资源类型或数量。
- 准备完成后只给出独立任务启动提示词，不自动创建新任务。
- 用户已于 2026-09-21 验收初始候选版本；当时曾同步到 `skills/prepare-skill-workbench/` 与 `.agents/skills/prepare-skill-workbench/`。
- 自 2026-09-21 起，`workbench/<skill-name>/` 是每个 skill 的唯一权威来源；skill 的创建、编辑和删除只作用于工作台。`skills/` 与 `.agents/skills/` 仅为派生副本，不得直接操作。
- 派生副本同步是独立、需明确授权的操作，不由验收或普通维护请求隐含授权。
- `1.1.0` 明确了工作区权威来源与交接边界。
- `1.2.0` 将工作区模板纳入发布包，统一由 `prepare-skill-workbench` 执行新工作区准备流程。
