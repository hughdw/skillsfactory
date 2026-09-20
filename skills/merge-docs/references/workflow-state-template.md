# `workflow-state.md` 模板

每次执行 `merge-docs` 时，先创建一份临时状态记录。它不是最终交付物，只用于锁定“当前在第几步、这一步能读什么、要产出什么、不能出现什么”。

推荐在**源文档目录**创建 `workflow-state.md`，并在每一步开始前、结束后各更新一次。这里的“源文档目录”指本次输入文档所在目录，也是默认产物输出目录；**不是仓库根目录，也不是当前 shell 的 `cwd`**。

只填写当前步骤需要的 contract。第 4 到第 7 步的 entry / exit 边界以 [workflow-checklist.md](workflow-checklist.md) 为准，不要在状态文件里重复抄写后续步骤规则。

`Current step` 固定写成 `Step N - 步骤名`，例如 `Step 4 - 合并并重组结构`。`SKILL.md` 中的条件块依赖这个格式匹配当前步骤。

填写时参照下方示例控制粒度：字段写到“足以锁定当前步骤职责”即可，不提前写下一步的目标、验证或文件职责。

```markdown
# merge-docs workflow state

## Run
- Source docs:
- Output dir:
- Current step:
- Status: not-started | in-progress | blocked | completed
- Current reference file:
- Last updated:

## Step contract
- Goal:
- Allowed inputs:
- Allowed reads:
- Working files:
- Output for this step:
- Must not read:
- Must not modify:
- Must not contain in output:

## Entry checklist
- [ ] Previous step is completed.
- [ ] Only the current step reference has been read.
- [ ] Later-step references have not been loaded.
- [ ] Current step forbidden items are written down before editing.

## Exit checklist
- [ ] Current step output is complete.
- [ ] Current step forbidden items are absent.
- [ ] Current step validation has run and passed.
- [ ] State is ready to advance to the next step.

## Notes / blockers
- 
```

## 填写示例（Step 4 刚开始）

下面示例演示“进入 Step 4、尚未开始写 `kb-structured-draft.md`”时的填写方式。重点是把当前步骤的输入、输出、禁区和允许读取范围锁定清楚，不把 Step 5 之后的职责提前写进来。

```markdown
# merge-docs workflow state

## Run
- Source docs:
  - `doc-1.md`
  - `doc-2.md`
  - `faq.md`
- Output dir: `/path/to/docs`
- Current step: Step 4 - 合并并重组结构
- Status: in-progress
- Current reference file: `references/step-4-merge-structure.md`
- Last updated: 2026-04-12 14:30 CST

## Step contract
- Goal: 把 Step 3 选出的可保留内容重组成知识库结构，生成 `kb-structured-draft.md`，作为后续回填引用的正文基线。
- Allowed inputs:
  - Step 1-3 的筛选结果与笔记
  - source docs 原文
- Allowed reads:
  - `references/step-4-merge-structure.md`
  - `references/workflow-checklist.md`
  - `workflow-state.md`
  - `doc-1.md`
  - `doc-2.md`
  - `faq.md`
- Working files:
  - `workflow-state.md`
  - `kb-structured-draft.md`
- Output for this step:
  - `kb-structured-draft.md`
- Must not read:
  - any later-step reference files
- Must not modify:
  - `doc-1.md`
  - `doc-2.md`
- Must not contain in output:
  - 正文引用标签，如 `[^1]`、`[1]`、`[OpenClaw][1]`
  - 底部链接定义，如 `[^1]: https://...`、`[1]: https://...`
  - 依据多源内容新写的总结句；无法无改写融合时，保留并列原句或标记 `待确认`

## Entry checklist
- [x] Previous step is completed.
- [x] Only the current step reference has been read.
- [x] Later-step references have not been loaded.
- [x] Current step forbidden items are written down before editing.

## Exit checklist
- [ ] Current step output is complete.
- [ ] Current step forbidden items are absent.
- [ ] Current step validation has run and passed.
- [ ] State is ready to advance to the next step.

## Notes / blockers
- Step 4 只做结构重组；引用提取和插标留到 Step 5 / Step 6。
- 如果某段内容必须改写才能融合，先并列保留原句或标记 `待确认`，不要强行熔成一句新话。
```

完成当前步骤后，只更新 `Status`、checklist 勾选和 `Notes / blockers`，并补记本步实际运行的校验结果；在 exit checklist 通过前，不要把 `Current step` 直接改成下一步。
