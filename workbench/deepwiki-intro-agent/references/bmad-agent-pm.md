`bmad-agent-pm` 是 BMad Method 中的产品经理智能体技能，代号为 John，负责规划阶段的需求管理、Epic/Story 拆分和实施就绪检查。 `agents.md:18-22`

## 核心功能

主要工作流：

- `PRD` - 创建、更新或验证产品需求文档
- `CE` - 创建 Epic 和 Story
- `IR` - 实施就绪检查
- `CC` - 纠偏（处理重大变更） `agents.md:18-22`

在 BMad Method 中的位置：

- 属于阶段 2（规划）和阶段 3（解决方案设计）
- 在 PRD 创建后负责 Epic/Story 拆分
- 确保规划文档与实施需求的一致性 `named-agents.md:30-40`

## 使用方式

直接调用：
在 IDE 中输入 `bmad-agent-pm` 即可加载该智能体。 `commands.md:76-84`

菜单触发器：
加载智能体后，可以使用以下短代码触发相应工作流：

- `PRD` - 启动 PRD 工作流
- `CE` - 创建 Epic 和 Story
- `IR` - 实施就绪检查
- `CC` - 纠偏流程 `agents.md:18-22`

## 自定义能力

`bmad-agent-pm` 支持通过 TOML 文件进行自定义，包括：

- 团队级自定义： `_bmad/custom/bmad-agent-pm.toml` （提交到 git）
- 个人级自定义： `_bmad/custom/bmad-agent-pm.user.toml` （gitignore） `customize-bmad.md:76-84`

可自定义项：

- `icon` - 智能体图标
- `role` - 角色描述
- `communication_style` - 沟通风格
- `principles` - 原则列表（追加模式）
- `persistent_facts` - 持久化事实（组织规则、合规要求等）
- `menu` - 菜单项（可通过 code 替换或添加） `customize-bmad.md:92-157`

## 典型工作流程

1. **创建 PRD**：在新对话中调用 `bmad-agent-pm`，运行 `PRD` 工作流
2. **拆分 Epic/Story**：架构完成后，再次调用 PM 智能体，运行 `CE` 工作流
3. **实施就绪检查**：在架构师智能体中运行 `IR`，验证所有规划文档的一致性 `getting-started.md:147-176`

## Notes

- 该智能体是 BMad Method 生命周期模块的一部分，技能文件位于 `src/bmm-skills/2-plan-workflows/bmad-agent-pm` `marketplace.json:52-54`
- 每个工作流建议在新对话中运行，以避免上下文限制问题 `getting-started.md:119-125`
- 自定义时请勿复制整个 `customize.toml`，只包含需要修改的字段 `customize-bmad.md:86-90`