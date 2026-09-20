---
name: deepwiki-citations
description: Deterministically normalize citations in DeepWiki-generated Markdown reports. Convert inline markers into linked Markdown footnotes, or remove markers such as [1](#0-0) and citation excerpts while retaining only **File:** path (Lx-y) lines. Handles thread markers like BMAD-METHOD:8-8 and response-link markers. Use when cleaning, preserving, or linking a trailing Citations section.
---

# DeepWiki Citations

Use the bundled script for every rewrite. It has two deterministic actions:

- `footnotes` (default): replace each marker with a numbered footnote and rebuild Citations as footnote definitions.
- `strip`: remove the markers and all citation excerpts, retaining only each original `**File:** path (Lstart-end)` line.

DeepWiki reports use either thread markers such as `BMAD-METHOD:8-8` or response markers such as `[1](#0-0)`.

## Workflow

1. Locate the DeepWiki Markdown report and its trailing `Citations` heading.
2. Run the bundled script. Use `--action strip` for the compact citation-list workflow:
   - Preview: `python3 scripts/cite_to_footnotes.py <report.md> --action strip`
   - Rewrite in place: `python3 scripts/cite_to_footnotes.py <report.md> --action strip --in-place`
   - Write another file: `python3 scripts/cite_to_footnotes.py <report.md> --action strip --output <out.md>`
   - Restrict stripping to a marker type with `--mode thread` or `--mode response`; it removes both types by default.
3. Verify that no targeted inline markers or citation excerpts remain. The Citations section must contain only its heading and original `**File:**` lines.

## Footnote mode

Omit `--action strip` to preserve the established footnote conversion behavior. It auto-detects the marker format, drops excerpts, and writes `[^n]` definitions. Override detection with `--mode thread` or `--mode response`.

## Guarantees

- The script skips markers in fenced code blocks.
- `strip` does not require every marker to have a matching citation entry.
- `strip` preserves the original file-location text instead of normalizing it.

## Resource

- [scripts/cite_to_footnotes.py](scripts/cite_to_footnotes.py): deterministic citation converter and stripper.
