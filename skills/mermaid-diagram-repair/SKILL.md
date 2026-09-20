---
name: mermaid-diagram-repair
description: Repair Mermaid diagram syntax in Markdown when Mermaid blocks fail to parse or render. Use when Codex needs to fix Mermaid parse errors, fence naked Mermaid source, rewrite complex node labels as quoted labels, replace literal newline escapes with HTML line breaks, or simplify node ids. Trigger on requests such as “修 Mermaid 流程图”, “mermaid 报错”, “Parse error on line”, “修复 Mermaid 语法”, or “让 mermaid 能渲染”.
---

# Mermaid Diagram Repair

## Overview

Repair Mermaid source in Markdown or documentation when the main problem is diagram syntax, parser errors, or rendering failures rather than citation cleanup or document formatting.

## Workflow

1. Locate the failing Mermaid block and read the parser error caret or token hint before editing.
2. Ensure the diagram is fenced as a Mermaid code block:

````markdown
```mermaid
flowchart TD
...
```
````

3. Apply the smallest syntax fix that removes the parser error.
4. Re-check the same block before touching any other Mermaid block.

## Common Repairs

- Rewrite complex node labels as quoted labels, for example `A["文本"]` instead of `A[文本]`, when labels contain punctuation, parentheses, slashes, plus signs, or spaces that confuse the parser.
- Replace literal `\n` inside node labels with `<br/>`.
- Keep node ids simple and stable, such as `A`, `B`, `Q1`, or `H`.
- Preserve the existing diagram type unless the source is already malformed beyond repair.

## Flowchart Notes

- When the parser points near `(`, `/`, `+`, or mixed punctuation inside `[...]`, assume the label should usually be quoted.
- Prefer fixing labels over rewriting edges or changing diagram structure.
- If the source contains naked Mermaid statements in normal prose, fence them before making deeper syntax changes.

## Verification

Confirm all of the following before finishing:

- The failing block is fenced with ```` ```mermaid ````.
- The token near the reported parse error is either removed, quoted, or rewritten into valid Mermaid syntax.
- Literal `\n` inside node labels have been replaced with `<br/>` when line breaks are needed.
- Node ids remain simple and consistent after the edit.
- Only the broken Mermaid block was changed unless another block had the same confirmed issue.
