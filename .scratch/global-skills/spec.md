# 用户级 Skill 管理

## 目标

通过 SkillsFactory CLI 盘点用户级技能目录，将选中的实体 Skill 迁入仓库根目录的 `global-skills/`，并按需在用户级目录创建和移除指向库内 Skill 的软链接。全局技能库受 Git 忽略，独立于 `sync` 的发布流程。

## 盘点和配置

- `global-skills list` 展示全局技能库和所有配置目录的直属 Skill 条目。实体 Skill 是包含普通文件 `SKILL.md` 的实体目录。列表显示各链接的目标和状态，按目录分别展示同名安装。
- 默认配置存放在 `config/global-skills.json`。`--config` 可选用完整的替代配置。每个 Agent 有一个默认链接目录和零个或多个额外盘点目录，新增 Agent 可通过增加配置项实现。多个 Agent 使用同一个目录时只处理一次。
- Claude Code 默认使用 `~/.claude/skills`，Codex 默认使用 `~/.agents/skills`，Antigravity 默认使用 `~/.gemini/config/skills`。Antigravity 还盘点 `~/.gemini/antigravity/skills`、`~/.gemini/antigravity-cli/skills` 和 `~/.gemini/skills`。

## 迁入和链接

- `global-skills move --from <已配置的目录> <技能名...>` 移动选中的实体 Skill 并原位回链。已有链接可盘点，迁入时保留外部链接。库内目标被占用时保留来源和目标。回链失败时尝试恢复来源，恢复时保留来源位置新出现的内容并报告实际路径。
- `global-skills link add|remove <技能名...> --agent <标识符>` 允许多次指定 `--agent`。`link remove` 也可用 `--dir` 选择一个已配置的目录，包括兼容目录。`add` 只从库内实体 Skill 创建链接，已有正确直连可直接跳过。`remove` 只解除指向当前库同名路径的直连，包括悬空和手动创建的直连。实体目录、库内内容、外部链接和间接链接保留。
- `global-skills uninstall` 将选中的实体 Skill 移到 `.skills-factory/global-skill-backups/` 中的唯一位置，并输出实际备份路径。`global-skills link replace` 校验同名库内 Skill，备份现有实体安装后在原位创建直连。回链失败时尝试恢复来源，原路径被占用时保留备份并报告。两条命令支持多个技能名和 Agent，也支持按已配置的目录选择。
- 写命令默认预览，传入 `--apply` 才写入。预检有任一冲突时整批保留原状。预检通过后若执行中出现单项失败，逐项报告并保留已经成功的改动。命令可通过识别已完成的项安全重试。

## 验收

在临时仓库和模拟用户目录验证默认映射、配置覆盖、同名安装、单项和批量迁入、兼容目录回链、多目标增删、冲突整批阻断、悬空链接、失败恢复与重试。既有 CLI 测试继续通过。
