---
name: prepare-skill-workbench
description: 在 SkillsFactory 中编写新 Skill 前，澄清需求、确认简报并初始化隔离工作区。用户要求规划新 Skill 或准备其工作区时使用；验证工作区后交接给独立任务。
metadata:
  version: "1.1.0"
---

# 准备 Skill 工作区

交付 `workbench/<skill-name>/`、已确认的 `BRIEF.md` 和独立 Agent 任务的启动提示词。

## 1. 读取工作区约定

定位包含根 `README.md`、`skills/` 和 `workbench/` 的 SkillsFactory 仓库。阅读仓库中的 `workbench/README.md` 及 `workbench/_template/` 下的 `AGENTS.md` 和 `BRIEF.md`。工作台 README 用于确认目录布局、权威来源和通用验收约定，两个模板用于确认交接边界和简报结构。缺少仓库结构或模板时，报告缺失项并停止。

以用户提供的需求和明确允许的来源为依据。其他 Skill 或工作区中的文件只有在用户明确授权且记录了具体路径和用途后才能用来拟定简报。

## 2. 确认准备摘要

提出 Skill 名称，并按 `workbench/_template/BRIEF.md` 的章节顺序展示准备摘要。名称使用小写字母或数字组成的字段，字段之间可以用单个连字符连接，总长度少于 64 个字符。

从请求中推断已有信息，只询问会实质改变交付结果的问题。在允许使用的上下文中，逐项列出外部来源及用途。按工作台 README 的通用验收约定写出可观察的验收条件，并单列适用平台的专用检查。

取得用户对已展示摘要的明确确认后才创建工作区。摘要有变更时，展示更新后的版本并重新确认。

## 3. 初始化并填写简报

从当前加载的 `SKILL.md` 所在目录运行：

```bash
python3 scripts/prepare_workbench.py --repo-root <absolute-repository-root> --name <skill-name>
```

将两个参数替换为仓库绝对路径和已确认的名称。脚本负责校验名称、仓库和模板，复制模板并替换占位符。目标工作区已存在时，保留现有内容，报告冲突并停止本次初始化。由用户选择以新名称重新准备，或另行发起现有工作区的维护任务。

按已确认的摘要填写生成的 `BRIEF.md`，完成模板的全部章节。无依赖、可选平台适配或平台专用检查时，在对应字段写“无”。按简报记录的用途使用外部来源。复制或修改外部材料须有用户授权。只有用户明确要求时才将其材料复制到 `references/` 或 `fixtures/`。

## 4. 验证并交接

交接前检查：

- `AGENTS.md` 和 `BRIEF.md` 已使用目标名称，且没有残留 `<skill-name>` 占位符。
- `drafts/`、`references/`、`fixtures/` 和 `notes/` 均已创建。
- `BRIEF.md` 各章节已填实并与确认摘要一致。允许使用的上下文足以完成独立任务，外部来源均列明路径和用途。
- 本次写入限于新工作区，且尚未创建目标 Skill 的候选 `SKILL.md`。需要修正时，只在新工作区内处理。

报告工作区绝对路径和简报中的关键边界，交付一段可直接使用的启动提示词，例如：

```text
在 <absolute-workbench-path> 发起的独立任务中，先读该工作区的 AGENTS.md 和 BRIEF.md，再按其中的读写边界、任务范围和验收标准编写 Skill。
```

交付提示词后停止。独立任务由用户发起。
