---
name: markdown-export-tag-cleaner
description: Remove private inline export tags from Markdown files, especially AI or research-report exports that contain artifacts like `citeturn19search6...`, `entity["organization","FFmpeg",...]`, or raw `turn...search...` marker payloads embedded in prose. Use when Codex needs to strip those tags, preserve readable entity names, and leave normal Markdown citations or footnotes alone.
---

# Markdown Export Tag Cleaner

## Overview

Clean Markdown exports that contain private inline tag wrappers instead of normal prose. Use the bundled script for deterministic cleanup: remove `cite` tags entirely, unwrap `entity` tags to their human-readable label, and optionally drop unknown tag kinds after review.

## Workflow

1. Confirm the file really contains export-tag artifacts rather than normal Markdown citations. Typical patterns are `cite...`, `entity...`, or visible `turn12search4` payload fragments.
2. Inspect which tag kinds appear before editing:

```bash
rg -o "[[:alpha:]]+" path/to/file.md | sort | uniq -c
```

3. Run [scripts/clean_export_tags.py](scripts/clean_export_tags.py) on the file.
4. Re-scan for leftovers and spot-check the sentences around former `entity` tags to confirm the readable name survived cleanly.
5. If unknown tag kinds remain, decide whether to keep them for manual review or rerun with `--drop-unknown`.

## Quick Start

Preview to stdout:

```bash
python scripts/clean_export_tags.py path/to/report.md
```

Overwrite the file in place:

```bash
python scripts/clean_export_tags.py path/to/report.md --in-place
```

Write to a separate file:

```bash
python scripts/clean_export_tags.py path/to/report.md --output cleaned.md
```

Drop every remaining private tag kind after review:

```bash
python scripts/clean_export_tags.py path/to/report.md --in-place --drop-unknown
```

## What The Script Does

- Remove every `cite...` span.
- Replace `entity["type","Label",...]` with `Label`.
- Leave unknown tag kinds untouched by default and report them in the summary so cleanup stays conservative.
- Skip fenced code blocks by default so Mermaid or code samples are not rewritten accidentally.

## Command Reference

- `--in-place`: overwrite the input file.
- `--output PATH`: write the cleaned Markdown to another file.
- `--drop-unknown`: remove unknown `kind...` spans instead of leaving them in place.
- `--include-code-blocks`: also clean fenced code blocks.

## Limits

- Do not use this skill for normal footnote repair, citation renumbering, or reference-block cleanup. Use `docx-markdown-normalizer` or `markdown-citation-sync` for those workflows.
- `entity` unwrapping assumes the readable label is the second item in the exported payload array. If the payload shape differs, the script leaves that tag untouched unless `--drop-unknown` is set.
- The script removes wrappers, not downstream spacing issues. Always spot-check a few sentences after cleanup.

## Verification

Confirm all of the following before finishing:

- No ``, ``, or `` markers remain unless intentionally preserved unknown tags are still under review.
- Former `entity` spans now read as plain names such as `FFmpeg` or `OpenCV`.
- No normal Markdown links, footnotes, or bottom references were changed unintentionally.
- Fenced code blocks stayed unchanged unless `--include-code-blocks` was used.
