# SkillsFactory

这个仓库用于创建和维护面向各类 Agent 的 Skills，不限定特定 Agent 平台。目前收录的技能主要覆盖文档整理、Markdown 清理与图表修复；每个技能目录中的 `SKILL.md` 包含完整的触发条件、操作流程和验证要求。

## 按任务开始

- [查找技能](#技能一览)，并按[使用方式](#使用方式)加载。
- [创建或迭代技能](workbench/README.md#创建隔离工作区)，在工作台维护权威源码。
- [同步技能](#同步-skill)，先预览，再按需明确授权执行。
- 了解[工作台与派生副本的管理规则](workbench/README.md#权威来源与派生副本)和 [Agent 工作约定](AGENTS.md)。

## 目录约定

- [`skills/`](skills/)：经明确授权同步的技能交付副本，用于查阅和使用，不直接维护。
- [`workbench/`](workbench/)：技能的权威源码及创建、迭代过程材料，包括参考资料、测试材料与实验记录。详见其 [使用说明](workbench/README.md)。
- `.agents/skills/`：供 Agent 发现技能的派生副本目录，不作为权威来源。

## 技能一览

技能按“能力领域 → 功能子类 → 技能”分层组织，每项技能按主要用途归入一个子类。新增技能优先归入既有子类；无法覆盖时，再扩展子类或能力领域。

“标签”列标注技能直接涉及的平台、仓库、工具或文档格式等实体；标签不表示技能仅限于这些实体，提示词来源保留在“备注”列。

### 内容生产

创建、编辑或整合内容，产出面向读者的文稿、知识文档或介绍提示词。

#### 写作与编辑

面向读者创建或修改文本，兼顾表达效果与作者原意。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [external-writing](skills/external-writing/) | 外部写作与编辑 | 为面向外部读者的写作和现有文本编辑提供指南，兼顾读者背景与作者原意。 | 撰写 PR 描述、发布说明、公告等外部沟通内容，或审校和编辑已有文档。 | `GitHub` | GPT-6.2 官方优化提示词 |

#### 文稿与资料整合

融合多份输入，产出统一文稿或可长期维护的知识文档。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [merge-drafts](skills/merge-drafts/) | 草稿合并 | 以最佳基础稿为骨架，融合多份草稿或提纲，产出统一的成稿。 | 合稿、整合多个候选版本，或从多篇草稿中形成一篇最终文章。 | `Markdown` | |
| [merge-docs](skills/merge-docs/) | 文档合并 | 将两份及以上相关文档整合为可长期维护的知识库标准文档。 | 合并资料入库、综合多份说明，且需要保留引用可追溯性和流程产物。 | `Markdown` | |

#### 仓库介绍提示词

为仓库 Agent 介绍设计结构化、以证据为依据的提示词。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [deepwiki-intro-agent](skills/deepwiki-intro-agent/) | DeepWiki Agent 介绍 | 生成可直接发送给 DeepWiki 的提示词，按固定结构产出以仓库证据为依据的中文 Agent 介绍。 | 需要详细介绍 BMAD-METHOD 仓库中的某个 Agent，且要求结构稳定、不臆造仓库未声明的事实。 | `DeepWiKi`、`BMAD-METHOD` | |

### 文档治理

整理已有文档中的引用、导出标记、文本结构与图表语法。

#### 引用治理

整理引用标记，并维护引用与正文、参考文献之间的关联。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [deepwiki-citations](skills/deepwiki-citations/) | DeepWiki 引用处理 | 规范 DeepWiki Markdown 报告中的引用标记，可转换为链接脚注，或移除标记并保留文件定位信息。 | 清理 DeepWiki 导出的 `Citations` 区块、线程标记或响应链接标记。 | `DeepWiKi`、`Markdown` | |
| [markdown-citation-sync](skills/markdown-citation-sync/) | Markdown 引用同步 | 在同一文档的两个 Markdown 版本间同步行内脚注和底部参考文献定义。 | 清理版文档丢失 `[^n]` 引用标记，且与原始引用版内容顺序基本一致。 | `Markdown` | |

#### 标记清理

清除导出产生的私有内联标签，保留可读内容。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [markdown-export-tag-cleaner](skills/markdown-export-tag-cleaner/) | Markdown 导出标签清理 | 清除 Markdown 导出文件中的私有内联标签，并保留可读的实体名称。 | 处理 `cite...`、`entity...` 或 `turn...search...` 等导出残留。 | `Markdown` | |

#### 结构与图表修复

修复列表编号、缩进、嵌套关系以及 Mermaid 图表语法。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [markdown-list-structure](skills/markdown-list-structure/) | Markdown 列表结构修复 | 检查并修复 Markdown 有序列表的编号、缩进与嵌套层级。 | 列表编号跳号、重复，或说明文字、代码块、子列表没有正确归属时。 | `Markdown` | |
| [mermaid-diagram-repair](skills/mermaid-diagram-repair/) | Mermaid 图表修复 | 用最小改动修复 Markdown 中无法解析或渲染的 Mermaid 图表语法。 | Mermaid 报错、未使用代码围栏、复杂节点标签或换行导致图表无法渲染。 | `Mermaid`、`Markdown` | |

### 技能工程

支持技能的任务定义、开发准备与后续工程流程。

#### 任务定义与工作区

为技能开发明确任务边界、验收要求，并准备隔离工作环境。

| 技能 | 中文 | 简要说明 | 适用场景 | 标签 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [prepare-skill-workbench](skills/prepare-skill-workbench/) | 技能工作区准备 | 为新 skill 澄清任务边界并初始化隔离工作区。 | 在编写候选 skill 前，确认简报、复制模板并准备独立工作区。 | `SkillsFactory` | |

## 使用方式

根据任务选择对应目录中的 `SKILL.md`。技能的安装位置、自动发现和显式调用方式由目标 Agent 决定。其中带有 `scripts/` 的技能提供确定性的命令行工具；运行前请先阅读该技能的说明和验证步骤。

### 通用主体与平台适配

- `SKILL.md` 及其必要的脚本、参考资料构成技能主体；平台或工具依赖应明确说明。
- `agents/openai.yaml` 是可选的平台适配元数据，不是所有 Agent 的必需文件；其中的 `$skill-name` 写法不是跨平台统一调用语法。
- 按实际需要添加平台适配文件，不要求每个技能都配齐各平台配置。

新增或迭代技能只维护工作台中的权威源码；派生副本须经用户明确授权后同步。具体规则见[工作台使用说明](workbench/README.md#权威来源与派生副本)。

## 同步 Skill

使用仓库 CLI 将标准工作台发布包同步到 `skills/`。默认只预览；显式添加 `--apply` 才执行，不弹交互确认。

```bash
# 预览一个或多个技能，也可使用 --all
python3 scripts/skills_factory.py sync prepare-skill-workbench deepwiki-intro-agent

# 确认后执行；选中目标目录会与发布包对齐，包括删除目标独有文件
python3 scripts/skills_factory.py sync prepare-skill-workbench --apply
```

需要 Python 3.10+，无需第三方依赖。仅识别 `workbench/<工作区>/drafts/<技能名>/SKILL.md`；不猜测历史材料的发布源，不删除无对应发布源的存量技能，也不更新 Agent 发现副本。完整规则、安全边界、恢复说明及测试命令见 [CLI 使用说明](docs/skills-factory-cli.md)。

## 管理跨仓库 Skill 软链接

使用同一个 CLI 管理其它本地仓库中**指向本仓库 `skills/<技能名>/` 的软链接**。按 Skill 独立创建，支持批量操作，不复制内容、不自动同步工作台。以下路径请替换为实际使用方仓库路径。

```bash
# 展示全部已登记链接位置，或检查指定仓库的默认位置
python3 scripts/skills_factory.py links list
python3 scripts/skills_factory.py links list --repo /path/to/project

# 预览批量创建；显式 --apply 才写入
python3 scripts/skills_factory.py links add --repo /path/to/project merge-docs external-writing
python3 scripts/skills_factory.py links add --repo /path/to/project merge-docs external-writing --apply

# 移除软链接，不删除被指向的 Skill；不传 --apply 则只预览
python3 scripts/skills_factory.py links remove --repo /path/to/project merge-docs --apply

# 只取消位置登记，保留所有链接
python3 scripts/skills_factory.py links forget --repo /path/to/project --apply
```

默认位置为使用方仓库的 `.agents/skills/`，可通过 `--skills-dir .claude/skills` 等内部相对目录覆盖。`add/remove` 支持多名称或 `--all`；添加 `--all` 只选择当前 Skill，不自动跟随未来新增项。同名其它链接或真实内容不会被覆盖；登记表保存在本仓库的 `.skills-factory/registry.json`，不纳入 Git。来源校验、路径边界、悬空链接和失败恢复规则见 [CLI 使用说明](docs/skills-factory-cli.md#跨仓库-skill-软链接管理)。

## 管理用户级 Skill

`global-skills` 盘点 Claude Code、Codex 和 Antigravity 的用户级技能目录。可以选中实体 Skill 迁入本仓库的 `global-skills/`，在原位回链，再按需为其他 Agent 创建链接。全局技能库受 Git 忽略。

```bash
python3 scripts/skills_factory.py global-skills list
python3 scripts/skills_factory.py global-skills move --from ~/.claude/skills foo
python3 scripts/skills_factory.py global-skills link add foo --agent claude-code --agent codex
python3 scripts/skills_factory.py global-skills uninstall foo --agent claude-code
python3 scripts/skills_factory.py global-skills link replace foo --agent claude-code
```

卸载和替换会把实体 Skill 备份到 `.skills-factory/global-skill-backups/`。写入命令默认预览，确认后追加 `--apply`。Agent 目录映射由 [默认配置](config/global-skills.json) 管理。完整命令和自定义配置见 [CLI 使用说明](docs/skills-factory-cli.md#全局技能管理)。

## 创建新 Skill

按 [workbench 使用说明](workbench/README.md) ，从 [workbench/_template/](workbench/_template/) 复制专用工作区，再在其 `BRIEF.md` 定义本次任务的目标、允许使用的上下文和验收标准。模板中的 `AGENTS.md` 默认隔离其他 skill 的上下文；验收后权威源码仍保留在 `workbench/<skill-name>/drafts/<skill-name>/`，不自动迁入或同步到派生目录。
