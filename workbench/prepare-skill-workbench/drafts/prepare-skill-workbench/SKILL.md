---
name: prepare-skill-workbench
description: 为 SkillsFactory 中的新 skill 澄清需求并准备隔离工作区。用户想在编写 skill 前确认任务边界、验收标准或初始化工作区时使用。交付经确认的 BRIEF、目录骨架和独立任务提示词。
metadata:
  version: "1.2.0"
---

# 准备 Skill 工作区

本任务只在新建的 `workbench/<skill-name>/` 内写入。交付工作区后停止，候选 `SKILL.md` 由后续独立任务编写。

## 1. 确认目标仓库和简报

找到包含 `README.md`、`skills/` 和 `workbench/README.md` 的 SkillsFactory 仓库根目录。找不到时，指出缺失的仓库标记并停止。初始化需要 Python 3，脚本和模板均随当前 skill 提供。

读取同一 skill 目录下的[简报模板](assets/workbench-template/BRIEF.md)和[工作区指令模板](assets/workbench-template/AGENTS.md)。根据用户提供的材料，按简报模板的章节列出准备摘要，另附建议的 skill 名称和工作区路径。名称须少于 64 个字符，由小写英文字母或数字组成，可以用单个连字符分隔各段。只询问会实质改变结果的信息。需要使用其他 skill 或工作区的材料时，先在摘要中列出来源和用途并取得确认。

在用户明确确认摘要后才初始化。如果用户修改方案，更新摘要并再次取得确认。

## 2. 初始化工作区

从当前加载的 skill 根目录运行：

```bash
python3 scripts/prepare_workbench.py --repo-root <absolute-repository-root> --name <skill-name>
```

脚本校验输入，从随包模板生成目录骨架，并替换 `AGENTS.md` 和 `BRIEF.md` 的名称占位符。以脚本输出的路径为准。如果目标工作区已存在，报告冲突并结束本次初始化。用户可选择其他名称，或另行发起现有工作区的维护任务。

## 3. 填写并验证简报

按照已确认的摘要和模板中的填写提示，完成生成的 `BRIEF.md`。允许使用的其他来源按路径或链接逐项注明用途。复制用户材料到工作区须经用户明确要求。

交接前逐项检查：

- `AGENTS.md` 和 `BRIEF.md` 使用目标名称，且均无残留的 `<skill-name>`。
- `drafts/`、`references/`、`fixtures/` 和 `notes/` 均已生成。
- `BRIEF.md` 的每个章节都有具体内容，列明允许使用的上下文和可验证的验收条件。
- `drafts/` 仅包含模板骨架。本次写入均位于新建工作区内。

## 4. 交接

报告工作区的绝对路径，概括经确认的任务边界，并提供一段供用户启动独立 Agent 任务的提示词：

```text
在 <absolute-workbench-path> 中工作。先阅读 AGENTS.md 和 BRIEF.md，按其中的上下文边界、交付要求和验收标准执行。
```

提供提示词后结束本次准备。由用户启动后续任务。
