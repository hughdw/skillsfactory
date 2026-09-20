---
name: merge-docs
description: 多文档合并技能。将 2 份或以上主题相关、内容重叠或互补的文档整合为一份适合知识库保存、检索与维护的标准化文档。用于“合并文档入库”“整理成知识库文档”“综合这几份资料”“把多份文档合成一份可沉淀的说明文档”“merge docs for knowledge base”等场景。
---

# 多文档合并入库

将多份相关文档整理成一份可长期维护的知识库文档，而不是简单拼接原文。

## 输入

- 接收 2 份或以上相关文档路径。
- 是否适合直接合并，由 Step 1 判断。

## 执行原则

- 按顺序执行。
- 每一步只读取当前步骤对应的 step reference；控制文件只包括 [references/workflow-state-template.md](references/workflow-state-template.md) 和 [references/workflow-checklist.md](references/workflow-checklist.md)。
- 开始前，在输入文档所在目录创建 `workflow-state.md`，按模板锁定当前步骤、允许读取范围、产物和禁区。
- 每一步开始前和结束后都对照 checklist；未通过当前步骤 exit checklist 前，不进入下一步。
- 产物边界、引用可追溯性、可改写范围和文件所有权，以当前 step reference 与 checklist 为准。

## 步骤导航

`workflow-state.md` 的 `Current step` 固定写成 `Step N - 步骤名`。只读取对应 reference：

1. `Step 1 - 阅读全部材料` -> [references/step-1-read-all-docs.md](references/step-1-read-all-docs.md)
2. `Step 2 - 选择合并骨架` -> [references/step-2-select-skeleton.md](references/step-2-select-skeleton.md)
3. `Step 3 - 提取有效内容` -> [references/step-3-extract-content.md](references/step-3-extract-content.md)
4. `Step 4 - 合并并重组结构` -> [references/step-4-merge-structure.md](references/step-4-merge-structure.md)
5. `Step 5 - 汇总引用与外链` -> [references/step-5-extract-references.md](references/step-5-extract-references.md)
6. `Step 6 - 回填引用与外链` -> [references/step-6-insert-citations.md](references/step-6-insert-citations.md)
7. `Step 7 - 做标准化处理` -> [references/step-7-standardize.md](references/step-7-standardize.md)
8. `Step 8 - 打磨最终入库稿` -> [references/step-8-optimize-final.md](references/step-8-optimize-final.md)
9. `Step 9 - 输出合并报告` -> [references/step-9-output-report.md](references/step-9-output-report.md)

## 默认产物

如果用户未明确指定输出文件名，在输入文档所在目录输出以下文件：

- `workflow-state.md`
- `kb-structured-draft.md`
- `kb-references.md`
- `kb-cited-draft.md`
- `kb-standardized-draft.md`
- `kb-final.md`
- `merge-report.md`

如内容需要，输出以下文件：

- `metadata.md`
- `faq.md`
- `glossary.md`
