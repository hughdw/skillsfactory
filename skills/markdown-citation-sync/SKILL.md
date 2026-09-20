---
name: markdown-citation-sync
description: Sync inline footnote citation tags and bottom footnote/reference definitions between two corresponding Markdown versions of the same document. Use when one Markdown draft retains `[^n]` citations or a full footnote block and another companion draft has the cleaned text but lost the citation markers, especially after DOCX/PDF-to-Markdown cleanup, quote normalization, unknown-character removal, or similar formatting passes.
---

# Markdown Citation Sync

## Overview

Restore footnote-style citations from a reference Markdown file into a companion Markdown draft that preserved the same content order but lost the citation tags. Use the bundled script for deterministic line matching and footnote block replacement instead of redoing the alignment manually.

## Workflow

1. Confirm the reference file and target file are companion drafts of the same document. This skill assumes paragraph order is mostly unchanged.
2. Run [scripts/sync_markdown_citations.py](scripts/sync_markdown_citations.py) with the reference file first and the cleaned target file second.
3. Review the diff around list items, formulas, and heavily rewritten paragraphs. Those are the most common places where citation placement falls back to end-of-line insertion.
4. Keep the target file's cleaned wording and formatting. Let the script replace inline `[^n]` tags and the bottom footnote definition block.
5. Stop and inspect manually if the script reports an unmapped citation line. That usually means the target draft diverged too far for safe automatic sync.

## Quick Start

Run in place:

```bash
python scripts/sync_markdown_citations.py source-with-citations.md target-cleaned.md --in-place
```

Write to a new file:

```bash
python scripts/sync_markdown_citations.py source-with-citations.md target-cleaned.md --output merged.md
```

Typical use case from conversion cleanup workflows:

```bash
python scripts/sync_markdown_citations.py \
  format_adjustment/deep-research-report-from-docx-format-reference-tags.md \
  format_adjustment/deep-research-report-format-rm-unknown-character.md \
  --in-place
```

## What The Script Does

- Split the reference Markdown into body content and bottom footnote definitions.
- Strip existing inline `[^n]` tags from the target body so reruns do not duplicate citations.
- Remove any existing bottom footnote block from the target before rebuilding it from the reference file.
- Match citation-bearing lines from the reference file against the target file in order, using normalized text and limited fuzzy fallback.
- Insert inline `[^n]` tags into the corresponding target lines while keeping the target file's cleaned text.
- Append the reference file's footnote definitions to the updated target body.

## Matching Rules

- Normalize curly quotes, long dashes, whitespace runs, escaped `\(` `\)` `\[` `\]`, and angle-bracket URLs.
- Tolerate leading list marker differences such as `1.` versus `1)` and `-` versus `*`.
- Match lines in order; the script is designed for companion drafts, not arbitrarily reordered documents.
- Append the final citation on a matched line to end-of-line if the exact insertion position cannot be recovered safely.

## Limits

- Support only Markdown footnote syntax of the form `[^n]` in the body and `[^n]: ...` in the bottom definition block.
- Do not use this skill when sections have been significantly reordered or rewritten. The line matcher is intentionally conservative.
- Do not assume the script can repair malformed footnote numbering schemes. It copies the reference file's numbering as-is.

## Command Reference

- `--in-place`: overwrite the target file.
- `--output PATH`: write the merged result to a new file.
- `--lookahead N`: control how many target lines to scan ahead when matching sequentially.
- `--fuzzy-threshold FLOAT`: require a higher or lower fuzzy match score before accepting a fallback line match.

## Resource

- [scripts/sync_markdown_citations.py](scripts/sync_markdown_citations.py): deterministic citation sync utility used by this skill.
