# SkillsFactory CLI

`sync` 将工作台中的权威发布包单向同步到 `skills/`。`links` 管理本仓库及其它仓库中指向 `skills/` 下 Skill 的软链接。`agent-links` 管理目标仓库内的 Agent 技能目录链接。`global-skills` 盘点用户级 Skill、将选中的 Skill 迁入全局技能库，并管理用户级软链接。工作台维护与派生副本的授权规则见 [Workbench](../workbench/README.md#权威来源与派生副本)。

## 环境与运行

需要 Python 3.10 或更新版本，无需安装 Python 依赖。`sync` 和 `links` 从脚本所在位置定位 SkillsFactory。`agent-links` 省略 `--repo` 时使用已安装的 Git 从当前工作目录定位目标仓库。

```bash
# 查看帮助
python3 scripts/skills_factory.py sync --help

# 预览一个或多个技能，不写入
python3 scripts/skills_factory.py sync prepare-skill-workbench
python3 scripts/skills_factory.py sync prepare-skill-workbench deepwiki-intro-agent

# 预览全部标准发布包
python3 scripts/skills_factory.py sync --all

# 确认范围后显式执行
python3 scripts/skills_factory.py sync prepare-skill-workbench --apply
python3 scripts/skills_factory.py sync prepare-skill-workbench deepwiki-intro-agent --apply
python3 scripts/skills_factory.py sync --all --apply
```

从其他目录使用时，将入口路径换成脚本的绝对路径即可。

必须指定至少一个技能名，或单独使用 `--all`；两者互斥。多个名称以空格分隔，重复名称会去重。没有发布包时，`--all` 成功退出且不写入。

**默认只有预览；`--apply` 才是本次同步的明确授权。** 命令不逐项弹出确认。预览列出新增、修改、删除和汇总；目录也作为条目展示，文件内容、权限及文件/目录类型的差异均会进入计划。退出码 0 不表示“没有差异”，只表示预览或执行成功。

执行时重新检查全部选中对象、计算新计划，不会复用之前的预览。如果在两次命令间改动了文件，实际执行的变更可能与之前的预览不同。

## 发布源与身份

```text
workbench/<工作区>/
├── BRIEF.md                     # 不发布
├── fixtures/                    # 不发布
├── notes/                       # 不发布
├── references/                  # 工作区外围材料，不发布
└── drafts/
    └── <技能名>/                # 完整发布包
        ├── SKILL.md
        ├── scripts/             # 按实际情况存在
        ├── references/          # 包内资源，发布
        └── agents/              # 可选平台适配，按原样发布
                ↓
skills/<技能名>/
```

- 只发现上述固定层级下具有 `SKILL.md` 的目录，不搜索更深层的候选，不选择所谓“最新版本”。
- 工作台顶层的 `_template` 目录保留为忽略项。技能随包提供的模板等资源与发布包一同同步。历史目录未整理成标准发布包前不参与同步，也不会从现有交付副本反推源码。
- 一个工作区可有多个发布包。包目录名是命令中的技能名，全部标准发布源中的名称必须唯一；即使仅指定一个技能，全局同名来源也会阻止同步，以免掩盖身份歧义。
- `SKILL.md` 的 `name` 必须与包目录名一致，`description` 必须非空。其他内容元数据仅对选中包检查；无效的未选中包不会阻止有效包同步，但发现路径的软链接、非法目录结构及全局名称冲突仍会报错。
- 缺少 `SKILL.md` 的目录不作为发布包；显式指定它会报“找不到标准发布包”。
- 工具只检查发布结构、名称/描述和文件安全，不解析 `BRIEF.md` 的验收状态，也不验证技能的业务效果或自动升级版本。使用者负责确认发布就绪。

### Frontmatter 格式

`SKILL.md` 使用 UTF-8（允许 BOM），顶部用独立的 `---` 行包围 frontmatter。`name` 和 `description` 是顶层、未加引号的键。例如：

```yaml
---
name: example-skill
description: >-
  描述技能用途和触发条件。
metadata:
  version: 1.0.0
---
```

为保持零依赖，校验器只读取这两个字段，不是通用 YAML 解析器。支持普通单行字符串、YAML 单引号字符串（用 `''` 转义单引号）、JSON 兼容的双引号字符串，以及 `|` / `>` 块字符串及其常见修饰符。不支持这两个字段中的锚点、别名、标签、集合、跨行引号字符串或 YAML 专有双引号转义；需要此类内容时请改用块字符串。空值、布尔值和纯数字不能代替字符串。其他字段原样保留，不做完整 YAML schema 校验。

## 镜像与安全边界

**只对选中技能做镜像，不对整个 `skills/` 做全库镜像。**

| 情况 | 行为 |
| --- | --- |
| 源端新增文件或目录 | 在选中交付目录新增 |
| 文件内容、权限或条目类型不同 | 更新，以工作台为准 |
| 目标独有文件或目录 | 删除，预览明确列出 |
| 内容和权限相同 | 不重复写入文件 |
| 没有对应发布源的现有技能 | 保持不动 |
| 工作台中删除了整个发布包 | 不自动删除已发布技能；显式指定该名称会报错 |
| 未选中的技能或 Agent 发现入口 | 保持不动 |

内容按字节摘要比较，不仅比较时间戳。复制保留普通文件权限，包括执行位，并对齐目录权限；不承诺保留所有者、ACL、扩展属性或目录时间戳。未变化文件不因同包其他文件更新而被重写。只改变文件时间戳不构成同步差异。

任意层级的 `.git`、`.DS_Store`、`__pycache__`、`*.pyc`、`*.pyo` 被过滤；目标目录中已有的这些内容也会列入删除。其他正常隐藏文件按原样发布，因此执行前仍需检查包中是否混入不应交付的内容。

工作台、工作区、`drafts`、发布包和 `skills` 根目录必须是实际目录。选中包及选中目标的内部只接受普通文件和目录，拒绝软链接（包括悬空链接）和管道、设备文件等特殊文件；过滤杂项前也先检查此边界，不能用忽略目录藏入链接。不会沿链接访问或清理其他位置。未选中交付目录中的链接不参与操作。

本命令不修改 Agent 发现目录、技能索引，也不执行 Git 提交。其它仓库指向本仓库 `skills/<技能名>/` 的软链接由 `links` 管理，不属于 `sync` 的操作对象。

## 写入失败与恢复

1. 先校验全部选中对象，任一失败则整批不写入。
2. 有变更且传入 `--apply` 时，才在仓库根目录创建 `.skills-factory-sync-*` 事务目录。
3. 准备全部待发布内容和已有目标的恢复副本，并检查准备结果；确认全部就绪后才改动交付目录。
4. 只更新有变化的文件，单个文件使用替换操作，避免复制中途暴露半份内容；**整批同步不是原子可见的**。
5. 写入失败后停止，并尝试反向恢复本次全部已触及的目标。新建的交付目录恢复为不存在。
6. 恢复失败时返回错误，列出未恢复目标、备份路径和保留的事务目录；不会自动删除这些恢复资料。写入或恢复期间收到键盘中断时，也会保留恢复资料并报告位置，不声称已经自动回滚。

若已完成执行或回滚但临时资料清理失败，命令会警告并给出路径。先确认目标状态，再手动处理残留资料；工具不会自动清理以前的残留事务。

**不要并发运行同步，也不要同时修改相关源或目标。** 工具能检测部分准备期间的变化，但不提供并发锁、持久事务日志或断电/强制终止后的自动恢复保证。遇到残留事务或恢复错误，应先核对备份和交付目录，再采取恢复操作，不要直接重跑并删除备份。

## Skill 软链接管理

`links` 管理**本仓库或其它仓库中指向本仓库 `skills/<技能名>/` 的软链接**。它不复制 Skill、不修改链接指向的内容、不隐式运行 `sync`，也不扫描整台电脑。自定义链接位置应避开工作台及其它存放 Skill 内容的目录：在其中创建链接可能导致后续校验或同步失败。

### 常用命令

以下 `/path/to/project` 是使用方仓库的示例路径，请替换成实际路径。默认链接目录为该仓库的 `.agents/skills/`。

```bash
# 帮助
python3 scripts/skills_factory.py links --help
python3 scripts/skills_factory.py links add --help

# 展示本仓库默认位置和全部已登记位置的实际状态
python3 scripts/skills_factory.py links list

# 在仓库根目录显式检查本仓库
python3 scripts/skills_factory.py links list --repo .

# 检查指定位置，即使它尚未登记；展示不会写入登记表
python3 scripts/skills_factory.py links list --repo /path/to/project
python3 scripts/skills_factory.py links list --repo /path/to/project --skills-dir .claude/skills

# 预览批量创建软链接
python3 scripts/skills_factory.py links add --repo /path/to/project merge-docs external-writing

# 明确授权创建；实际添加时自动登记位置
python3 scripts/skills_factory.py links add --repo /path/to/project merge-docs external-writing --apply

# 引入当前全部 Skill；以后新增的 Skill 不会自动建立链接
python3 scripts/skills_factory.py links add --repo /path/to/project --all --apply

# 使用其它内部目录；同一仓库可以分别管理多个链接位置
python3 scripts/skills_factory.py links add --repo /path/to/project --skills-dir .claude/skills merge-docs --apply

# 预览/执行移除，只解除软链接，不删除被指向的 Skill
python3 scripts/skills_factory.py links remove --repo /path/to/project merge-docs
python3 scripts/skills_factory.py links remove --repo /path/to/project merge-docs --apply
python3 scripts/skills_factory.py links remove --repo /path/to/project --all --apply

# 只取消位置登记，不操作链接；也可用于已经不存在的仓库
python3 scripts/skills_factory.py links forget --repo /path/to/project
python3 scripts/skills_factory.py links forget --repo /path/to/project --apply
```

`add/remove` 必须提供至少一个 Skill 名或单独使用 `--all`，两者互斥；名称去重，不提供链接别名。一次写命令只操作一个链接位置，不跨仓库批量写入。`list` 不传 `--repo` 时总览本仓库默认位置和登记位置，同一位置只显示一次；此时不能单独指定 `--skills-dir`。`list` 不接受 `--apply`。

**所有写命令默认只预览，显式 `--apply` 才写入，无交互确认。** 每次重新检查实际状态，预览不是获批快照。

### 来源、指向和冲突

- Skill 来源是本仓库的 `skills/`，不要求存在对应工作台。尚未交付到 `skills/` 的内容须先单独运行 `sync`。
- 显式选择的 Skill 必须是实际目录，包含普通文件 `SKILL.md`，元数据格式沿用上文规则：`name` 与目录名一致、`description` 非空。选中内容内部仅接受普通文件和目录，拒绝软链接及特殊文件。
- 添加 `--all` 检查当前 `skills/` 下含 `SKILL.md` 的直接子目录；普通根文件和没有 `SKILL.md` 的普通目录不参与。候选无效或存在软链接包时整批报错，不静默跳过，也不自动修正存量数据。没有候选则不创建目录或登记表。
- 本仓库中新建链接使用相对路径，随仓库移动后仍指向同一派生副本；其它仓库中新建链接使用绝对路径。只移动其它使用方仓库，链接仍可访问原 Skill，原登记位置会显示不存在，使用新路径再次添加可登记新位置。移动 SkillsFactory 会使跨仓库绝对链接失效，不提供自动搬迁或修复。
- 只认可链接名与所指向本库 Skill 名一致的直接链接。工具创建的绝对链接及手工创建的规范相对链接均可识别；链式链接、指向其它 Skill 或其它来源的链接不视为本库对应链接。

| 位置的实际状态 | 添加 | 移除指定名称 |
| --- | --- | --- |
| 不存在 | 创建链接（本仓库使用相对路径，其它仓库使用绝对路径） | 无操作 |
| 正确指向本库对应 Skill | 保持链接不变，必要时登记位置 | 只解除链接 |
| 指向本库对应 Skill，但源已不存在 | 源校验失败，整批拒绝 | 允许解除悬空链接 |
| 其它链接 | 冲突，整批拒绝 | 拒绝删除 |
| 真实文件或目录 | 冲突，整批拒绝 | 拒绝删除 |

移除 `--all` 只选择该位置中属于本库的链接，包括悬空链接和 Git 已跟踪的链接，保留所有其它内容。预览逐项列出将移除的链接，只有 `--apply` 才执行。登记表中有记录不构成删除许可；登记过的链接被换成真实目录或其它链接后仍受保护。没有强制覆盖模式。

### 链接位置与登记表

- `--repo` 指向已经存在的使用方仓库目录，不强制要求含 `.git`；根路径先规范化，可以通过仓库根的路径别名指定。
- `--skills-dir` 必须是仓库内部的非空相对目录，不接受绝对路径、`..` 或仓库根自身。仓库根以下的目录及父级必须是实际目录，禁止通过软链接重定向。本仓库的 `skills/` 及其子目录不能作为链接位置；不能通过 `--repo` 将嵌套在本仓库中的目录指定为使用方仓库。
- 添加时可以创建缺失的链接目录；移除后保留空目录及登记，不自动清理已有父目录。
- 登记表为 SkillsFactory 内的 `.skills-factory/registry.json`，该目录已加入 `.gitignore`。它只记录仓库绝对路径和内部相对目录，是本机索引，不是链接实际状态或链接所有权证明。
- 预览、展示和无操作的命令不创建登记表；首次实际添加且需要登记位置时创建。本仓库默认位置 `.agents/skills` 无须登记；其它位置的正确手工链接可以通过再次 `add --apply` 登记，不重建原链接。
- 展示会检查实际目录，区分有效链接、悬空链接、源异常、其它链接、其它内容、空目录及位置不存在。总览始终检查本仓库默认位置，并去重已登记的相同位置；不会自动登记、清理过期记录或找出其它未登记位置中的手工链接。
- `forget` 只移除一个位置的登记记录，支持缺失或已被替换的位置；保留链接与目录。默认位置取消登记后仍会被总览发现。最后一条登记取消后保留空登记表。
- 登记表内容损坏、版本不支持，或状态目录/登记表被换成软链接时会报错，不静默重置或覆盖。

### 写入失败和恢复

整批先校验再执行；任一来源、路径或冲突校验失败，不写入链接或登记表。执行期间再检查相关状态，但**不提供并发锁**。

有实际变更的 `--apply` 在系统临时目录（遵循 `TMPDIR`）准备恢复资料：`recovery.json` 记录链接位置、修改前后的精确指向及登记表路径；已有登记表另存 `registry.before.json`。链接操作完成后，以同目录文件替换更新登记表，避免暴露半份 JSON；整批操作不是原子可见的。

执行异常时尝试恢复已触及的链接及登记表，并只移除本次新建且仍为空的目录。不会递归清理使用方目录；恢复时遇到其它内容也不会强制覆盖。恢复失败时返回 1，报告未完成事项和保留资料路径。写入或恢复中断时保留资料，不声称已自动回滚。正常完成或成功回滚后清理本次恢复资料。

不要并发运行写操作或同时修改相关路径。对断电、强制终止及其它进程修改不承诺自动恢复。恢复资料位于系统临时目录，可能被系统清理；遇到异常应及时检查实际链接和登记表，必要时先保存恢复资料。工具不自动处理此前残留事务。

## Agent 技能目录链接管理

使用方仓库的 `.agents/skills` 是共享技能目录。Codex 和 Antigravity 直接发现其中的技能，Claude Code 可通过 `.claude/skills → ../.agents/skills` 发现同一组技能。使用 `links add` 和 `links remove` 管理本仓库或其它仓库共享目录里的单个 Skill 软链接。

```bash
# 检查当前 Git 仓库或显式指定的仓库
python3 /path/to/SkillsFactory/scripts/skills_factory.py agent-links list
python3 scripts/skills_factory.py agent-links list --repo /path/to/project

# 预览并接入 Claude Code
python3 scripts/skills_factory.py agent-links add claude-code --repo /path/to/project
python3 scripts/skills_factory.py agent-links add claude-code --repo /path/to/project --apply

# 向共享技能目录添加一个 Skill
python3 scripts/skills_factory.py links add --repo /path/to/project merge-docs --apply

# 只解除 Claude Code 的目录链接
python3 scripts/skills_factory.py agent-links remove claude-code --repo /path/to/project --apply
```

- `--repo` 接受已存在的目录。省略时从当前目录定位 Git 工作树根，也可在 SkillsFactory 自身使用。定位失败时可显式指定目标目录。`list` 显示共享技能目录及三个 Agent 的状态，区分缺失、有效、悬空和冲突。检查顺利完成时返回 `0`，包括发现冲突的情况。
- `add` 和 `remove` 每次接受一个 Agent，名称为 `claude-code`、`codex` 或 `antigravity`。默认只预览，传 `--apply` 才执行文件系统变更。对 Codex 和 Antigravity，这两个操作都只说明它们如何发现技能，返回 `0`。它们会继续直接读取共享技能目录。
- Claude Code 的 `add` 按需创建共享技能目录和目录链接。直接指向共享技能目录的绝对路径或规范相对路径都可识别，已有有效链接会保留。对于正确指向但悬空的链接，只补建共享技能目录。`remove` 只解除正确指向的链接，包括悬空链接。共享技能目录、技能内容及父目录均保留。
- `.claude/skills` 已有真实内容或指向别处时，写操作报告冲突并保留原路径。`.agents/skills` 及 `.agents`、`.claude` 须为真实目录或缺失。`list` 报告这些路径的冲突，Claude Code 的写操作遇到冲突时返回 `2`。Codex 和 Antigravity 的 `add`、`remove` 不检查这些入口，目录状态可通过 `list` 查看。
- 写入前重新校验路径。创建失败时返回 `1`，按逆序尝试清理本次新建且仍为空的目录，并报告未能清理的路径。状态直接取自目标仓库，`agent-links` 不使用链接登记表。

## 全局技能管理

`global-skills/` 位于 SkillsFactory 仓库根目录，受 Git 忽略。它存放从用户级技能目录迁入的实体 Skill，独立于 `sync` 使用的 `workbench/` 和 `skills/`。从其他目录运行时，可用脚本绝对路径访问同一个全局技能库。

```bash
python3 scripts/skills_factory.py global-skills list
python3 scripts/skills_factory.py global-skills move --from ~/.claude/skills foo bar
python3 scripts/skills_factory.py global-skills move --from ~/.claude/skills foo bar --apply
python3 scripts/skills_factory.py global-skills link add foo --agent claude-code --agent codex --apply
python3 scripts/skills_factory.py global-skills link remove foo --agent codex --apply
python3 scripts/skills_factory.py global-skills link remove foo --dir ~/.gemini/antigravity-cli/skills --apply
python3 scripts/skills_factory.py global-skills uninstall foo --agent claude-code
python3 scripts/skills_factory.py global-skills link replace foo --agent claude-code
```

### 配置 Agent 目录

默认读取 [config/global-skills.json](../config/global-skills.json)。`agents` 对象的键是 `--agent` 使用的标识符。每项的 `directory` 是默认链接位置，可选的 `scan` 数组补充盘点和迁入的位置，也可供支持 `--dir` 的命令选择。可使用绝对路径和 `~/` 路径。CLI 在目录别名解析后的实际位置读写，解析到同一位置的入口只扫描和操作一次。

| Agent 标识符 | 默认链接位置 | 额外盘点位置 |
| --- | --- | --- |
| `claude-code` | `~/.claude/skills` | |
| `codex` | `~/.agents/skills` | |
| `antigravity` | `~/.gemini/config/skills` | `~/.gemini/antigravity/skills`、`~/.gemini/antigravity-cli/skills`、`~/.gemini/skills` |

可在默认配置中新增 Agent。仅适用于本机的映射可写入受 Git 忽略的 `.skills-factory/global-skills.json`。将 `--config` 放在子命令之前，每次运行读取指定的完整配置。

```bash
python3 scripts/skills_factory.py global-skills --config .skills-factory/global-skills.json list
```

共享目录中的同一个链接可被多个读取该目录的 Agent 发现。CLI 按配置管理链接位置，各 Agent 的发现范围由客户端决定。

### 盘点、迁入与链接

- `list` 扫描各目录的直属条目。实体 Skill 需包含普通文件 `SKILL.md`。列表按位置显示库内 Skill、已安装的实体 Skill、链接目标与状态。跨目录的同名安装各有一条记录。
- `move` 要求明确指定一个已配置的来源目录和一个或多个技能名。执行时移动整个目录，并在来源位置创建指向库内 Skill 的绝对软链接。技能包内部链接按原样保留。如果包里的相对链接指向包外，迁入后应检查其目标。已完成的原位回链可在重试时跳过。若回链失败，CLI 尝试恢复原目录。原位置已被占用时保留现有内容，并报告技能和可能保留的备份路径。
- `link add` 和 `link remove` 支持多个技能名及重复指定 `--agent`。`remove --dir` 可选定一个已配置的目录。创建时已有正确直连视为成功。移除只解除直接指向当前仓库 `global-skills/<技能名>` 的符号链接，包括手动创建的规范相对直连和悬空直连。库内 Skill 和父目录会保留。
- 所有写入命令默认预览，传入 `--apply` 才执行。预检发现任一冲突时整批停止。执行期间的单项失败通过退出码 `1` 和逐项结果报告，已成功的其他项目可保留并安全重试。
- `move`、`uninstall` 和 `link replace` 需要平台支持防覆盖重命名。跨文件系统时在两边暂存，完成操作后清理原目录暂存。强制终止后可根据来源、目标和两边的 `.skills-factory-move-*` 目录检查实际状态。

### 卸载实体 Skill 或替换为库内版本

- `uninstall` 将选中的实体 Skill 移出 Agent 扫描目录。位置已空时可安全重试。要解除库内直连，使用 `link remove`。
- `link replace` 先检查库内同名 Skill，再备份现有实体 Skill 并在原位创建软链接。已有正确直连时可安全重试。位置为空时可用 `link add`。如果创建链接失败，CLI 尝试恢复实体目录。原位置已被占用时，CLI 保留新出现的内容和备份，并报告恢复路径。
- 两条命令均支持多个技能名、重复指定 `--agent`，或用 `--dir` 选择一个已配置目录。它们只备份包含普通文件 `SKILL.md` 的实体 Skill，保留普通文件、其他目录和外部软链接。
- 每份备份保存在受 Git 忽略的 `.skills-factory/global-skill-backups/<唯一标识>/<技能名>/` 中。预览和实际执行各自生成路径，以 `--apply` 输出的路径为准。要手动恢复，先确认原位置为空。如果原位是本次替换创建的链接，可用 `link remove --apply` 解除，再将输出的备份目录移回原位。

## 退出码

| 退出码 | 含义 |
| --- | --- |
| `0` | 预览成功、执行成功或无须变更 |
| `2` | 参数、发布包元数据、身份或路径安全校验失败 |
| `1` | I/O、写入或恢复失败 |

错误写入 stderr，计划和成功提示写入 stdout。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

测试在临时仓库执行同步和软链接写入，并通过故障注入检查批量恢复及恢复失败时的资料保留，不向真实 `skills/` 执行同步，也不修改真实外部仓库。覆盖默认只读、批量选择、冲突保护、悬空链接、路径越界、父级软链接、登记表校验、幂等及取消登记等行为。

规格与实施记录：

- 功能一：[本地规格](../.scratch/skills-factory-cli/spec.md)、[实施问题](../.scratch/skills-factory-cli/issues/01-sync-cli.md)。
- 功能二：[本地规格](../.scratch/skill-links/spec.md)、[实施问题](../.scratch/skill-links/issues/01-links-cli.md)。
- 全局技能管理：[本地规格](../.scratch/global-skills/spec.md)、[实施问题](../.scratch/global-skills/issues/01-global-skills-cli.md)。

领域术语见 [GLOSSARY.md](../GLOSSARY.md)。
