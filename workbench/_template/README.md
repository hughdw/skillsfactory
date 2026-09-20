# 新 Skill 工作区模板

将本目录完整复制为新 skill 的专用工作区。一个工作区只服务于一个 skill，直到其正式版本验收并迁入 `skills/<skill-name>/`。

## 创建步骤

1. 复制模板：`cp -R workbench/_template workbench/<skill-name>`。
2. 在 `workbench/<skill-name>/BRIEF.md` 填写目标、边界、允许使用的上下文和验收标准。
3. 在该目录启动一个独立 Codex 任务，并以 `BRIEF.md` 为需求来源。
4. 在 `drafts/` 编写候选 `SKILL.md`；把本次任务明确允许的材料放在 `references/`，测试材料放在 `fixtures/`，实验和决策记录写入 `notes/`。
5. 验收后，将最终 skill 放入 `skills/<skill-name>/`；工作区继续保留，作为创建与迭代记录。

`AGENTS.md` 规定了本工作区的上下文隔离边界。若需参考其他 skill，必须由用户在 `BRIEF.md` 中明确列为允许来源。
