# 01 — 实现跨仓库 Skill 软链接管理

Status: ready-for-human

## 目标

按 [规格](../spec.md) 实现 `links list/add/remove/forget`、本机登记表、安全检查和批量恢复。

## 验收

- 默认预览、显式执行、单个及批量选择、实际状态展示和独立取消登记齐备。
- 路径越界、父级软链接、同名冲突、悬空链接、登记表异常及失败恢复具有回归测试。
- 现有 `sync` 测试保持通过；文档与命令一致。
- 不对真实外部仓库写入，不提交 Git。

## Comments

- 用户已确认全部设计规则，并修正语义为“软链接指向 Skill”，而不是“引用 Skill”。
- 用户已明确确认开始实现功能二。

- 功能二已实现，待使用者验收：`links list/add/remove/forget`、默认预览与显式执行、本机登记表、路径检查、冲突保护及批量恢复。
- 验证通过：`python3 -m unittest discover -s tests -q` 共 93 项（52 项新增软链接测试、41 项既有同步测试）；工作区准备测试另有 4 项通过。
- 覆盖同步联动：经本 CLI 创建的外部软链接在后续 `sync` 后仍可读到更新内容，链接与登记表不被同步重写。
- `git diff --check` 通过；真实目录 `links list` 无登记，未创建本机状态目录。
- 使用真实 `skills/` 和临时使用方目录，仅预览 `merge-docs external-writing` 成功；未创建链接、链接目录或登记表。
- 真实 `links add --all` 只读预览未通过（退出码 2）：存量 `skills/merge-drafts/SKILL.md` 的 `name` 为 `merge-drafts-v1.1`，与目录名 `merge-drafts` 不一致。其余 9 个 Skill 校验通过。保留整批拒绝规则，未自动修正技能内容。
- 未向真实 `skills/` 同步，未对真实外部仓库执行写入，未执行 Git 提交。
