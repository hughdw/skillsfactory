# deepwiki-intro-agent：任务说明

## 目标

创建一段可直接发送给 DeepWiki 的提示词。给定 BMAD-METHOD 仓库中的任意
Agent 名称或标识后，DeepWiki 应生成结构稳定、以仓库证据为依据的中文介绍，
整体形态与 `references/bmad-agent-analyst.md` 一致。

## 触发场景

用户希望详细介绍某个 Agent，例如：`详细介绍 bmad-agent-analyst`。

## 输入与预期产出

- 输入：Agent 的名称、技能 ID、菜单名或近似拼写。
- 输出：可直接发送给 DeepWiki 的提示词候选版及其独立使用说明。
- 候选版位置：`drafts/deepwiki-intro-agent/SKILL.md`；使用说明：`drafts/deepwiki-intro-agent/USAGE.md`。
- 唯一权威版本：`drafts/deepwiki-intro-agent/`。
- 派生副本：`../../skills/deepwiki-intro-agent/`，经用户明确授权后从权威版本同步。

## 范围外事项

- 不介绍某个特定 Agent 的实际内容。
- 不把候选版安装或迁入 `skills/`；`skills/` 与 `.agents/skills/` 只作为派生副本，同步需用户单独明确授权，验收本身不构成授权。
- 不要求 DeepWiki 输出仓库证据无法支持的字段值。

## 允许使用的上下文

- 当前工作区中的文件。
- 用户在本任务中明确提供的文件、链接和要求。
- `references/bmad-agent-analyst.md`：用于提炼目标输出的章节和信息粒度。
- `references/bmad-agent-pm.md`：用于定义“使用方式”和“自定义能力”章节的分组格式。
- `https://deepwiki.com/bmad-code-org/BMAD-METHOD`：提示词的目标仓库上下文。

## 验收标准

- 提示词可接收任意 Agent 标识，不写死 Analyst 的事实。
- 使用说明独立于可复制的 DeepWiki prompt。
- 输出章节顺序和表格列固定。
- 固定输出结构以单独代码块展示，字段填充规则与模板分离。
- 仓库缺少某字段时保留结构并明确标注，不臆造信息。
- 能处理近似拼写，并明确说明最终解析到的 Agent。
- 最终输出只包含 Agent 介绍，不混入检索过程或额外建议。

## 决策记录

- 参考文件没有一级标题；候选提示词沿用这一特征，以开场概述作为输出起点。
- 菜单项数量和激活步骤数量随 Agent 的真实定义变化，不强制固定数量；仅固定容器结构。
- 对缺失字段使用统一占位语句，使不同 Agent 的输出仍然可比较。
- 自定义内容使用“自定义文件”和“可自定义项”分组呈现；覆盖规则仅在有证据时补充。
- 使用方式单列直接调用与菜单触发器，避免把调用入口隐含在菜单能力中。
- 用户已于 2026-09-28 验收候选版本，并明确授权将权威版本同步为派生副本 `skills/deepwiki-intro-agent/`，同时登记仓库技能一览。
