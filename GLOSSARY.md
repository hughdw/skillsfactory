# SkillsFactory

本上下文涵盖 Skill 的工作台维护、发布同步、派生副本管理及 Skill 软链接管理。

## Language

**工作区（Workspace）**：
承载 Skill 开发活动的独立空间，包含需求、权威版本、参考材料、验收用例及过程记录。
_Avoid_：发布包、安装目录

**权威版本（Authoritative Version）**：
Skill 内容及配套资源的唯一维护依据；它与派生副本不一致时，以它为准。
_Avoid_：最新文件、安装副本

**发布包（Release Package）**：
从工作区选定用于交付的完整 Skill 内容，包括技能主文档及配套资源，不包含工作区外围的开发材料。
_Avoid_：整个工作区、单个草稿文件

**派生副本（Derived Copy）**：
由权威版本生成、供使用的交付副本，不是独立维护的内容来源。
_Avoid_：另一份源码、权威版本、Skill 软链接

**同步（Sync）**：
将选中发布包的派生副本与权威版本对齐的独立操作，包括清除该副本中已不属于发布包的内容；它不包含删除没有对应发布源的其他 Skill。
_Avoid_：双向合并、全库清理

**同步计划（Sync Plan）**：
一次同步预计产生的新增、修改和删除清单；预览计划不代表已经写入或已经获得执行授权。
_Avoid_：执行记录、已批准快照

**同步授权（Sync Authorization）**：
使用者对本次选中范围执行同步的明确许可；维护、验收或预览均不构成同步授权。
_Avoid_：默认发布、验收即发布

**Skill 软链接（Skill Symlink）**：
指向指定 Skill 派生副本的符号链接，不是 Skill 内容的副本或独立维护来源。
_Avoid_：Skill 引用、复制安装、另一份源码

**共享技能目录（Shared Skills Directory）**：
使用方仓库内集中存放 Skill 软链接、供该仓库的多个 Agent 发现同一组 Skill 的目录。
_Avoid_：技能源目录、用户级技能目录

**用户级技能目录（User-Level Skills Directory）**：
供一个或多个 Agent 在当前用户的各个项目中发现 Skill 的安装目录。
_Avoid_：共享技能目录、全局技能库

**全局技能库（Global Skills Library）**：
SkillsFactory 仓库中集中存放从用户级技能目录迁入的 Skill 的位置。
_Avoid_：共享技能目录、Agent 安装目录

**全局 Skill 软链接（Global Skill Symlink）**：
位于用户级技能目录中，直接指向全局技能库内某个 Skill 的符号链接。
_Avoid_：Agent 技能目录链接、Skill 派生副本

**Agent 技能目录链接（Agent Skills Directory Symlink）**：
使用方仓库内从某个 Agent 的技能发现入口指向共享技能目录的符号链接。
_Avoid_：单个 Skill 软链接

**链接位置（Link Location）**：
由使用方仓库及其内部一个存放 Skill 软链接的目录共同确定的位置；同一仓库可以有多个链接位置。
_Avoid_：引用位置、链接指向的 Skill 目录

**链接登记表（Link Registry）**：
记录已登记链接位置的本机索引，用于查找和检查 Skill 软链接；登记记录不代表链接仍然存在，也不构成覆盖或删除实际内容的授权。
_Avoid_：引用登记表、链接实际状态的权威记录、链接所有权证明
