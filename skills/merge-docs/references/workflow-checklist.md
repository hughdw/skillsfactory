# `merge-docs` 执行检查清单

配合 [workflow-state-template.md](workflow-state-template.md) 使用。每一步都先过 entry checklist，再执行；完成后先过 exit checklist，再进入下一步。

第 4 到第 7 步的边界、文件所有权和禁止事项以本文件为准；各 step reference 只负责说明该步骤要做什么、如何判断和必要示例。

## 目录

- [通用规则](#通用规则)
- [通用 Entry Checklist](#通用-entry-checklist)
- [通用 Exit Checklist](#通用-exit-checklist)
- [Step 4: 合并并重组结构](#step-4-合并并重组结构)
- [Step 5: 汇总引用与外链](#step-5-汇总引用与外链)
- [Step 6: 回填引用与外链](#step-6-回填引用与外链)
- [Step 7: 做标准化处理](#step-7-做标准化处理)

## 通用规则

命令中的 `<skill-root>` 表示当前加载的 `merge-docs` 技能所在目录（包含 `SKILL.md`）；运行前替换为其绝对路径，不依赖固定安装位置。

- 控制文件只包括本文件与 `workflow-state-template.md`；除它们外，每一步只读取当前步骤对应的 step reference。
- 没有锁定当前步骤的 `Goal`、`Output for this step` 和 `Must not contain in output`，不要开始写文件。
- 没有完成当前步骤前，不读取后续步骤的 reference 文件。
- 后续步骤的校验只能在对应步骤结束后运行，不能提前升级为当前步骤的前置条件。
- 任何一步只对自己的产物负责；如果发现当前产物已被后续步骤内容污染，停在当前步骤重写，不直接带着污染继续往后走。

## 通用 Entry Checklist

- [ ] `workflow-state.md` 已更新到当前步骤。
- [ ] 上一步已经标记为 completed。
- [ ] 除控制文件外，只读取了当前步骤对应的 reference 文件。
- [ ] 当前步骤的输入、输出、禁区已经写明。

## 通用 Exit Checklist

- [ ] 当前步骤产物已经生成或更新完成。
- [ ] 当前步骤禁区内容没有混入产物。
- [ ] 当前步骤专属校验已经执行并通过。
- [ ] `workflow-state.md` 已更新，允许进入下一步。

## Step 4: 合并并重组结构

### Entry

- [ ] Step 3 已完成。
- [ ] 当前 reference 是 `references/step-4-merge-structure.md`。
- [ ] 尚未读取 `references/step-5-extract-references.md` 及之后步骤的 reference。
- [ ] 已明确本步产物是 `kb-structured-draft.md`，职责是结构重组，不是引用处理。
- [ ] 已明确为保证 Step 6 准确插标，本步写入的正文不得改写已采纳原句或原列表项。

### Exit

- [ ] 已生成 `kb-structured-draft.md`。
- [ ] 写入的正文事实句和列表项都能回指到 source docs 中的原句、原列表项或连续句组；没有把多源内容熔成一条新改写句。
- [ ] 文件中没有正文引用标签，如 `[^1]`、`[OpenClaw][1]`、`[1]`。
- [ ] 文件末尾没有底部引用定义，如 `[^1]: URL` 或 `[1]: URL`。
- [ ] 没有生成或改写 `kb-references.md`、`kb-cited-draft.md`、`kb-standardized-draft.md`、`kb-final.md`。

### Quick checks

- `rg --pcre2 -n '\[\^\d+\]|\[[^]]+\]\[\d+\]|(?<!\[)\[\d+\](?![\]:])' kb-structured-draft.md`
- `rg -n '^\[(\^)?\d+\]:' kb-structured-draft.md`
- `python3 "<skill-root>/scripts/validate_kb_structured_draft.py" <文档目录>`

前两个命令都应无结果；只要命中，说明第 5 或第 6 步内容提前污染了第 4 步产物。第三个命令应通过；若失败，说明第 4 步写入了无法程序回指到 source docs 的正文句或列表项。

## Step 5: 汇总引用与外链

### Entry

- [ ] Step 4 已完成。
- [ ] 当前 reference 是 `references/step-5-extract-references.md`。
- [ ] 本步只处理 source docs 到 `kb-references.md` 的映射，不回写任何合并稿。
- [ ] 已明确本步校验对象是 `kb-references.md`，不是 `kb-structured-draft.md`。

### Exit

- [ ] 已生成 `kb-references.md`。
- [ ] 已运行 `python3 "<skill-root>/scripts/validate_kb_references.py" <文档目录>` 并通过。
- [ ] 没有修改 `kb-structured-draft.md`、`kb-cited-draft.md`、`kb-standardized-draft.md`、`kb-final.md`。
- [ ] 每条“引用标签 -> 上下文”都能回指到源文档中的具体位置或连续句组。

## Step 6: 回填引用与外链

### Entry

- [ ] Step 5 已完成且引用校验通过。
- [ ] 当前 reference 是 `references/step-6-insert-citations.md`。
- [ ] 已明确这是第一步允许把引用标签和底部链接定义写回合并稿。
- [ ] 已明确输出文件是 `kb-cited-draft.md`，不是覆盖 `kb-structured-draft.md`。
- [ ] 已明确本步回填引用只基于 Step 4 保留下来的原句、原列表项或连续句组，不使用语义最接近匹配。

### Exit

- [ ] 已生成 `kb-cited-draft.md`。
- [ ] 引用标签与底部链接定义只出现在 `kb-cited-draft.md` 及后续产物中。
- [ ] `kb-structured-draft.md` 保持不变，且仍然不含引用标签与底部链接定义。
- [ ] 所有新增引用都能回指到 `kb-references.md` 中的原句、原列表项或连续句组；无法精确定位的内容已标记为 `待确认`，没有按语义猜测强行插标。
- [ ] 没有生成或改写 `kb-standardized-draft.md`、`kb-final.md`。

## Step 7: 做标准化处理

### Entry

- [ ] Step 6 已完成。
- [ ] 当前 reference 是 `references/step-7-standardize.md`。
- [ ] 已明确本步输入文件是 `kb-cited-draft.md`。
- [ ] 已明确输出文件是 `kb-standardized-draft.md`，不是覆盖 `kb-cited-draft.md`。
- [ ] 已明确本步不重新做引用匹配，只整理并保留 Step 6 已回填好的引用。

### Exit

- [ ] 已生成 `kb-standardized-draft.md`。
- [ ] 引用标签与底部链接定义只出现在 `kb-standardized-draft.md` 及后续产物中。
- [ ] `kb-cited-draft.md` 保持不变，且引用位置未被错误挪动或丢失。
- [ ] 术语、层级、日期、冲突标记和引用格式已经统一。
- [ ] `kb-standardized-draft.md` 中保留引用的正文仍能回指到 source docs 中的对应原文；如做了顺句，只是小幅调整，没有改变事实、边界、来源归属或引用对应关系。
