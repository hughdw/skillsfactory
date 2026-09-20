---
name: markdown-list-structure
description: Check and repair Markdown ordered-list numbering and nesting. Use when list markers are skipped, duplicated, out of order, or when an item's explanatory text, code block, or sublist must be visibly nested beneath it.
---

# Markdown List Structure

Repair list structure with the smallest necessary edit. Preserve the document's prose, code samples, and intended hierarchy.

## Workflow

1. Inspect the Markdown source and identify list runs outside fenced code blocks. Treat each indentation level as an independent ordered-list sequence.
2. Within each run, make the markers continuous in their existing style: `1., 2., 3.` for numeric lists and `a., b., c.` for alphabetic lists. Reset numbering only when a new sibling-level list begins; do not infer a new list merely from a blank line.
3. Infer hierarchy from the content and nearby list items. Align sibling markers at the same indentation column; indent a child list relative to its parent rather than aligning it with the parent.
4. Make all material belonging to a list item a child of that item. This includes explanatory paragraphs, callouts, fenced code blocks, diagrams, and follow-up sublists that occur before the next sibling or a higher-level boundary.
5. Use the width of the parent marker plus its following space as the child-content indent. For example, content under `1. Item` begins with three spaces; content under `10. Item` begins with four spaces. Indent both fences and every line inside fenced code blocks by that amount so the block stays in the list item.
6. Preserve blank lines for readability and do not alter apparent list syntax inside fenced code blocks, quoted examples, tables, or literal command output.

## Verification

- Re-scan every ordered-list run to confirm no skipped, repeated, or reversed marker remains at the same level.
- Check that each item's following paragraphs and fenced blocks remain indented until its next sibling, parent boundary, or heading.
- Confirm nested lists use a deeper indent than their parent and sibling items share one indent level.
- Run `git diff --check` and visually inspect the edited sections for unintended prose or code changes.
