# Workbench

`workbench/` 保存创建和迭代 skill 时的过程材料。每个新 skill 使用一个独立工作区，以免被其他 skill 的上下文干扰。

## 创建隔离工作区

```bash
cp -R workbench/_template workbench/<skill-name>
```

随后在 `workbench/<skill-name>/BRIEF.md` 填写目标、边界、允许使用的上下文和验收标准，并在该目录启动独立 Codex 任务。

候选 `SKILL.md` 放在 `drafts/`；参考资料、测试材料与过程记录分别放在 `references/`、`fixtures/`、`notes/`。验收后的最终版本再迁入 `skills/<skill-name>/`；工作区则保留为过程记录。

模板中的 `AGENTS.md` 默认禁止读取或复用其他 skill，除非 `BRIEF.md` 明确列出允许的来源。
