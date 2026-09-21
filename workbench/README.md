# Workbench

`workbench/` 保存 skill 的权威版本及其创建、迭代过程材料。每个新 skill 使用一个独立工作区，以免被其他 skill 的上下文干扰。

## 权威来源与派生副本

- `workbench/<skill-name>/` 是该 skill 的唯一权威来源。创建、编辑和删除 skill 时，只操作对应工作区中的文件。
- `skills/<skill-name>/` 与 `.agents/skills/<skill-name>/` 只可作为派生副本，不得直接创建、编辑或删除。
- 将权威版本同步到派生目录属于独立操作，必须由用户明确授权并通过约定的同步流程执行；普通的 skill 创建、编辑或验收不隐含同步授权。
- 派生副本与工作台不一致时，以 `workbench/` 为准，不得通过反向修改工作台来迁就派生副本。

## 创建隔离工作区

```bash
cp -R workbench/_template workbench/<skill-name>
```

随后在 `workbench/<skill-name>/BRIEF.md` 填写目标、边界、允许使用的上下文和验收标准，并在该目录启动独立 Codex 任务。

skill 的 `SKILL.md` 和配套资源放在工作区的 `drafts/<skill-name>/`；参考资料、测试材料与过程记录分别放在 `references/`、`fixtures/`、`notes/`。验收后，权威版本仍保留在工作区；如需生成或更新派生副本，另行取得用户的明确同步授权。

模板中的 `AGENTS.md` 默认禁止读取或复用其他 skill，除非 `BRIEF.md` 明确列出允许的来源。
