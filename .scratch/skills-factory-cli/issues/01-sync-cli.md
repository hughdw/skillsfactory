# 01 — 实现权威发布包到 skills 的同步 CLI

Status: ready-for-human

## 目标

按 [规格](../spec.md) 实现功能一，提供默认预览、显式执行、多技能镜像、路径安全校验和批量失败恢复。

## 验收

- CLI、行为测试、使用说明齐备。
- 测试通过，真实仓库只读预览通过。
- 未同步真实交付副本，未实现功能二。

## Comments

- 用户已确认设计访谈 Q1–Q11 及完整共同理解，可以开始实现。

- 实现完成，待使用者验收：`scripts/skills_factory.py`、`tests/test_skills_factory.py` 及 `docs/skills-factory-cli.md`。
- 验证通过：新增 41 项同步测试、现有 4 项工作区准备测试及 `git diff --check`。
- 新增只读目录回滚测试发现 macOS 跨父目录回迁需要目录写权限，已修复并纳入回归。
- 真实仓库只读预览：`deepwiki-intro-agent` 无变更；`prepare-skill-workbench` 的 `SKILL.md` 与 `scripts/prepare_workbench.py` 待修改；新增 0、修改 2、删除 0。
- 未对真实仓库执行 `--apply`，未实现功能二，未执行 Git 提交。
