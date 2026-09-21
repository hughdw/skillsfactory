# 工作区边界

本目录只用于创建 `prepare-skill-workbench`。开始工作时，先阅读 `BRIEF.md`，并将其视为本次任务的需求与上下文边界。

## 允许的上下文

- 当前工作区中的文件；
- 用户在当前任务中明确提供的材料；
- `BRIEF.md` 的“允许使用的上下文”中逐项列出的来源。

## 隔离规则

- 不要检索、读取、引用或复用仓库中其他 `skills/` 或 `workbench/` 目录的内容，除非它在 `BRIEF.md` 中被明确允许。
- 不要因为目录名称相似而推断其他 skill 的约定、实现或提示词可用于当前工作。
- 需求不明确时，向用户澄清；不要以其他 skill 的实现补足需求。

## 产物规则

- 权威版本放在 `drafts/`，过程参考材料放在 `references/`，测试材料放在 `fixtures/`，设计与实验记录放在 `notes/`。
- 创建、编辑和删除 `prepare-skill-workbench` 时，只操作当前 `workbench/prepare-skill-workbench/` 工作区。
- 不要直接创建、编辑或删除 `skills/prepare-skill-workbench/` 或 `.agents/skills/prepare-skill-workbench/`；它们只可作为从当前工作区生成的派生副本。
- 同步派生副本是独立操作，必须由用户明确授权并通过约定的同步流程执行；验收当前工作区不等于授权同步。
- 派生副本与当前工作区不一致时，以当前工作区为唯一权威来源。
