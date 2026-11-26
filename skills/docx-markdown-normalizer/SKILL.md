---
name: docx-markdown-normalizer
description: Normalize Markdown files converted from DOCX, PDF, or research-export workflows when citations or bottom references are malformed. Use when Codex needs to clean inline citation labels, remove citation links, collapse escaped or double-bracket citations, renumber bottom reference sections, convert numbered references to bracket or footnote style, or remove duplicate raw-link lines. Trigger on requests such as “移除正文引用标签链接”, “去掉转义”, “统一脚注”, “重新编号底部参考文献”, or “清理 docx 转 markdown 的引用”.
---

# Docx Markdown Normalizer

## Overview

Normalize converted Markdown reports with deterministic citation and reference cleanup. Use the bundled script for citation/reference rewrites, and treat Mermaid parser errors as a separate skill.

## Quick Start

- Convert a converted report to footnotes and remove duplicated bottom-link lines:

```bash
python scripts/normalize_docx_markdown.py path/to/report.md --citation-style footnote --in-place
```

- Keep bracket-style citations but still unlink labels, renumber the bottom references, and collapse duplicates:

```bash
python scripts/normalize_docx_markdown.py path/to/report.md --citation-style bracket --in-place
```

- Preview the result without overwriting the original file:

```bash
python scripts/normalize_docx_markdown.py path/to/report.md --citation-style footnote > /tmp/report.normalized.md
```

## Workflow

1. Inspect the file for converted-citation damage:
   `[1](url)`, `[\[1\]]`, `[[1]]`, grouped inline links such as `[\[4\]\[5\]](url)`, grouped bottom entries such as `[1] [144]`, linked bottom reference heads such as `[\[1\]](url) Title`, or duplicated raw-link lines.
2. Run `scripts/normalize_docx_markdown.py` with the target citation style.
3. Review the diff around titled references, because entries like `Video Google: ...` are preserved as title + URL on one line.
4. If the script fails, inspect the first unmatched reference paragraph before editing broadly. The common cause is a linked reference head or grouped citation label that the input converter emitted in a nonstandard form.

## Script

`scripts/normalize_docx_markdown.py` performs these steps in one pass:

- Split the Markdown body from the bottom reference section.
- Unlink citation-style Markdown links in the body and bottom reference heads without touching normal prose links.
- Normalize citation labels outside fenced code blocks:
  `[\[12\]]`, `[[12]]`, `[12]`, `[^12]`, and grouped link labels such as `[\[12\]\[13\]](url)` all collapse to one target style.
- Parse the bottom reference section in its current order and assign new sequential numbers.
- Preserve one bottom entry per source even when the original entry carried multiple legacy numbers.
- Remove duplicated raw-link paragraphs by folding them into the numbered or footnote entry.
- Collapse adjacent duplicate citations after renumbering when multiple legacy numbers map to the same source.
- Emit either bracket citations (`[12]`) or footnote citations (`[^12]`) consistently.

The script intentionally avoids rewriting content inside fenced code blocks so code samples are not renumbered by accident.

## Verification

Confirm all of the following before finishing:

- Body citations no longer appear as linked labels, escaped labels, or double-bracket labels.
- The first bottom reference entry is recognized as a reference definition even when the source document originally emitted it as a link label.
- The bottom reference section contains one numbered entry per source, in continuous order.
- The body citation set matches the bottom reference definition set exactly.
- No grouped citation link such as `[\[12\]\[13\]](url)` remains in the body.
- No duplicate raw-link-only paragraphs remain under the bottom reference section.
