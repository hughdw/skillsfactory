# Issue tracker: Local Markdown

本仓库的 issue 和 spec 以 Markdown 文件保存在 `.scratch/` 中。

## 约定

- 每个功能一个目录：`.scratch/<feature-slug>/`。
- Spec 路径为 `.scratch/<feature-slug>/spec.md`。
- 每个实现 ticket 单独保存为 `.scratch/<feature-slug>/issues/<NN>-<slug>.md`，从 `01` 开始编号，不合并为单个 ticket 文件。
- 每个 issue 文件顶部附近的 `Status:` 行记录 triage 状态；角色字符串参见 `triage-labels.md`。
- 评论和对话历史追加到文件末尾的 `## Comments` 标题下。

## 发布到 issue tracker

在 `.scratch/<feature-slug>/` 下创建新文件；需要时创建目录。

## 获取相关 ticket

读取指定路径的文件。用户通常会直接提供路径或 issue 编号。

## Wayfinding 操作

供 `/wayfinder` 使用：一个 map 文件对应多个 child ticket。

- Map：`.scratch/<effort>/map.md`，包含 Notes、Decisions-so-far 和 Fog。
- Child ticket：`.scratch/<effort>/issues/NN-<slug>.md`，从 `01` 开始编号，正文记录问题。`Type:` 行记录 `research`、`prototype`、`grilling` 或 `task`；`Status:` 行记录 `claimed` 或 `resolved`。
- 依赖：在文件顶部附近使用 `Blocked by: NN, NN`。列出的文件全部为 `resolved` 时，该 ticket 才解除阻塞。
- Frontier：扫描 `.scratch/<effort>/issues/`，按编号选取第一个开放、未阻塞且未认领的文件。
- 认领：开始工作前设置并保存 `Status: claimed`。
- 完成：在 `## Answer` 下追加答案，将 `Status:` 设为 `resolved`，并向 map 的 Decisions-so-far 追加上下文摘要和链接。
