---
name: prepare-skill-workbench
description: 为 SkillsFactory 仓库中的新 skill 准备隔离工作区。当用户希望在编写候选 skill 之前澄清、规划或初始化新 skill 时使用；在经用户确认的准备摘要，以及完成并验证的 BRIEF 和目录骨架就绪后停止。
metadata:
  version: "1.1.0"
---

# 准备 Skill 工作区

把初步的 skill 想法转化为经过确认且相互隔离的 `workbench/<skill-name>/` 工作区。只完成创建前的准备，不编写或安装目标 skill。

## 保持单一权威来源

`workbench/<skill-name>/` 是目标 skill 的权威工作区；候选源码以其中 `drafts/` 下的版本为准。创建、编辑和删除目标 skill 时，只能操作该工作区。`skills/<skill-name>/` 和 `.agents/skills/<skill-name>/` 是派生副本，不得直接创建、编辑或删除。

同步派生副本是当前流程之外的独立操作。只有用户明确授权同步且仓库已有约定的同步流程时，才可从 `drafts/` 下的权威版本生成派生副本；准备、编写、编辑或验收 skill 均不隐含同步授权。派生副本与 `drafts/` 不一致时，以 `drafts/` 为准。

## 确认仓库边界

找到同时包含以下项目的 SkillsFactory 仓库根目录：

- `README.md`
- `workbench/README.md`
- `workbench/_template/AGENTS.md`
- `workbench/_template/BRIEF.md`
- `skills/`

阅读仓库 README、workbench README 和两个模板文件。不要通过查看 `skills/` 或 `workbench/` 下的其他目录来推断需求。如果当前环境没有上述结构，停止并说明这个仓库专用流程无法在此运行。

## 写入前准备任务简报

从用户的请求中合理推断已有信息，然后展示一份准备摘要，其中包括：

- 建议的 skill 名称；
- 目标；
- 触发场景；
- 输入和预期产出，包括位置；
- Agent 平台、工具与运行环境依赖，以及通用主体和可选平台适配的边界；
- 范围外事项；
- 允许使用的上下文，以及每项外部来源的用途；
- 可验证的验收标准；
- 已确认的设计决策。

名称使用小写字母、数字和连字符，长度少于 64 个字符。只询问会实质改变结果的缺失信息，不得通过阅读其他 skill 来补足空白。

用户明确确认摘要之前，不要创建工作区。此前笼统的“创建一个 skill”指令不等于确认一份尚未展示的摘要。如果用户修改方案，先更新摘要并再次确认。

## 以脚本确定性地初始化

确认后，从本 skill 目录运行自带脚本：

```bash
python3 scripts/prepare_workbench.py --repo-root <absolute-repository-root> --name <skill-name>
```

脚本负责校验名称、仓库结构和模板，拒绝已有目标，复制模板，并替换 `AGENTS.md` 与 `BRIEF.md` 中的 `<skill-name>`。脚本可用时，不要手工重复这些文件系统操作。

如果 `workbench/<skill-name>/` 已存在，不要覆盖、合并、删除或改名。报告冲突并停止本流程，询问用户是选择其他名称，还是另行启动针对现有工作区的后续流程；不要修改已有工作区。

## 完成 `BRIEF.md`

编辑生成的 `BRIEF.md`，根据已确认摘要为模板中的每个章节填写具体内容：

- 目标聚焦于目标 skill 应促成的结果。
- 触发场景包含用户可能实际使用的表述。
- 区分输入、交付物及其预期位置。
- 填写平台与工具依赖，列出通用主体和可选平台适配；没有依赖或适配时明确写“无”。
- 用有意义的范围外事项防止任务扩张。
- 先列出当前工作区和用户提供的上下文，再逐项列出其他允许来源及其用途。不要仅因某项来源可能有帮助就将其加入。
- 验收标准描述可观察行为或不变量，区分通用验收与平台专用检查；通用验收遵循 `workbench/README.md` 的编写与验收约定。
- 在决策记录中保留重要且已确认的取舍。

除非用户明确要求，不要把用户材料复制到 `references/` 或 `fixtures/`。在 `BRIEF.md` 中列出外部来源，不代表获得了复制或修改该来源的授权。

## 验证准备结果

确认：

- 生成的 `AGENTS.md` 和 `BRIEF.md` 包含目标名称，且没有残留 `<skill-name>` 占位符；
- `drafts/`、`references/`、`fixtures/` 和 `notes/` 均存在；
- `BRIEF.md` 的所有章节都有具体内容；
- 允许使用的上下文足以让后续任务执行隔离规则；
- 没有为目标 skill 创建候选 `SKILL.md` 或最终 `skills/<skill-name>/`。
- 没有创建、编辑或删除 `skills/<skill-name>/` 或 `.agents/skills/<skill-name>/`。

只在刚创建的工作区内修复问题，验证期间不要扩大上下文边界。

## 交接

报告创建的工作区路径并概括关键边界。提供一段用于启动独立 Agent 任务的提示词，但不要发送或执行它。根据已确认的简报调整提示词；可使用以下基础版本：

```text
只在 <absolute-workbench-path> 中工作。先阅读 AGENTS.md 和 BRIEF.md，并将它们视为任务与上下文边界。skill 的权威版本放在 drafts/，参考资料、测试材料和过程记录分别放入其指定目录。不要直接创建、编辑或删除 skills/<skill-name>/ 或 .agents/skills/<skill-name>/；如需同步派生副本，必须另行取得我的明确授权并使用仓库约定的同步流程。
```

完成交接后停止。不要自动创建另一个 Agent 任务；同步、安装或发布均需另行请求和授权。
