# Issue tracker: Local Markdown

本仓库的问题和规格以 Markdown 文件保存在 `.scratch/` 中。

## 约定

- 每个功能对应一个目录：`.scratch/<feature-slug>/`。
- 规格文件：`.scratch/<feature-slug>/spec.md`。
- 每个实施问题单独一个文件：`.scratch/<feature-slug>/issues/<NN>-<slug>.md`，从 `01` 开始编号，不使用合并的问题文件。
- 普通实施问题在文件顶部附近用 `Status:` 记录 triage 状态，取值见 [triage 标签](triage-labels.md)。Wayfinding 子票据使用下方单独的状态约定。
- 评论和讨论历史追加在文件底部的 `## Comments` 标题下。

## 发布到问题追踪器

在 `.scratch/<feature-slug>/` 下创建文件；必要时创建目录。

## 获取相关问题

读取指定路径的文件；用户通常会直接提供路径或问题编号。

## Wayfinding 操作

`/wayfinder` 的子票据与普通实施问题分别使用各自的状态模型；子票据的 `Status:` 表示执行状态，不使用 triage 标签。它使用一个 map 文件和每张票据对应的独立子文件。

- Map：`.scratch/<effort>/map.md`，包含 Notes、Decisions-so-far 和 Fog。
- 子票据：`.scratch/<effort>/issues/NN-<slug>.md`，从 `01` 开始编号，正文记录问题。`Type:` 记录类型（`research`、`prototype`、`grilling` 或 `task`）；新建时设 `Status: open`，认领后设为 `claimed`，完成后设为 `resolved`。
- 阻塞关系：在顶部附近写 `Blocked by: NN, NN`；列出的文件全部为 `resolved` 时解除阻塞。
- Frontier：扫描 `.scratch/<effort>/issues/`，找到开放、未阻塞且未认领的文件，按编号优先。
- 认领：开始工作前设置 `Status: claimed` 并保存。
- 完成：在 `## Answer` 下追加答案，将状态设为 `resolved`，并在 map 的 Decisions-so-far 中追加上下文指针（摘要和链接）。
