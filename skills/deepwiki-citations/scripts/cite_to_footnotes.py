#!/usr/bin/env python3
"""Normalize DeepWiki report citations deterministically.

Supports two DeepWiki export formats, detected automatically:

* Thread format: inline markers look like `BMAD-METHOD:8-8` (thread:line-range)
  and map to citations by line range.
* Response format: inline markers look like `[1](#0-0)` (already-numbered
  Markdown links) and map to citations by their label number.

Both formats share a trailing `Citations` section of `**File:** path (Lx-xx)`
entries followed by fenced excerpts. The script can either:

  1. Replaces each inline marker with a numbered footnote reference `[^n]`.
  2. Rebuilds the Citations section as footnote definitions
     (`[^n]: `path` (Lx-xx)`) and drops all excerpts.
  3. In thread mode, reuse the same footnote number when the same
     (file, line range) is cited more than once; or
  4. Remove inline markers and retain only the original `**File:**` lines in
     the Citations section.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

THREAD_MARKER_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_-]*):(\d+)-(\d+)\b")
RESPONSE_MARKER_RE = re.compile(r"\[(\d+)\]\(#(\d+)(?:-(\d+))?\)")
CITATIONS_HEADING_RE = re.compile(r"^#{1,6}\s*Citations\s*$", re.IGNORECASE)
CITATION_ENTRY_RE = re.compile(r"\*\*File:\*\*\s*(.+?)\s*\(L(\d+)(?:-(\d+))?\)")
FILE_LINE_RE = re.compile(
    r"^\s*\*\*File:\*\*\s*.+?\s*\(L\d+(?:-\d+)?\)\s*$"
)
FENCE_LINE_RE = re.compile(r"^\s*```")


def split_citations(text: str) -> tuple[str, str, str | None]:
    """Split the report into (body, citations_block, heading)."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if CITATIONS_HEADING_RE.match(line):
            return "\n".join(lines[:i]), "\n".join(lines[i:]), line
    return text, "", None


def parse_citations(block: str) -> list[tuple[str, int, int]]:
    """Parse `**File:** path (Lstart-end)` entries into (file, start, end)."""
    citations = []
    for match in CITATION_ENTRY_RE.finditer(block):
        file_path = match.group(1).strip()
        start = int(match.group(2))
        end = int(match.group(3) or match.group(2))
        citations.append((file_path, start, end))
    return citations


def index_by_range(
    citations: list[tuple[str, int, int]],
) -> dict[tuple[int, int], list[int]]:
    """Map (start, end) to the indices of matching citations."""
    index: dict[tuple[int, int], list[int]] = {}
    for i, (_, start, end) in enumerate(citations):
        index.setdefault((start, end), []).append(i)
    return index


def detect_mode(body: str) -> str | None:
    """Return 'response', 'thread', or None based on the markers present."""
    if RESPONSE_MARKER_RE.search(body):
        return "response"
    if THREAD_MARKER_RE.search(body):
        return "thread"
    return None


def rewrite_body(body: str, marker_re: re.Pattern, replace) -> str:
    """Replace markers outside fenced code blocks.

    A marker trailing a closing fence is moved to its own line after the
    block, so the footnote does not stay glued to the closing fence.
    """
    out_lines: list[str] = []
    in_fence = False
    for line in body.split("\n"):
        fence = FENCE_LINE_RE.match(line)
        if fence and in_fence:
            idx = line.find("```")
            out_lines.append(line[: idx + 3])
            trailing = marker_re.sub(replace, line[idx + 3 :]).strip()
            if trailing:
                out_lines.append(trailing)
            in_fence = False
        elif fence and not in_fence:
            out_lines.append(line)
            in_fence = True
        elif in_fence:
            out_lines.append(line)
        else:
            out_lines.append(marker_re.sub(replace, line))
    new_body = "\n".join(out_lines)
    return re.sub(r"(\[\^\d+\])[ \t]{2,}", r"\1 ", new_body)


def strip_markers(body: str, mode: str) -> str:
    """Remove DeepWiki markers outside fenced code blocks."""
    marker_patterns = {
        "response": [RESPONSE_MARKER_RE],
        "thread": [THREAD_MARKER_RE],
        "both": [RESPONSE_MARKER_RE, THREAD_MARKER_RE],
    }

    def remove(match: re.Match) -> str:
        return ""

    result = body
    for pattern in marker_patterns[mode]:
        result = rewrite_body(result, pattern, remove)
    return "\n".join(line.rstrip() for line in result.split("\n"))


def retain_file_lines(block: str) -> list[str]:
    """Return only top-level DeepWiki citation file-location lines."""
    return [line.strip() for line in block.split("\n")[1:] if FILE_LINE_RE.match(line)]


def strip(text: str, mode: str = "auto") -> str:
    """Remove inline markers and citation excerpts, preserving File lines."""
    body, block, heading = split_citations(text)
    new_body = strip_markers(body, "both" if mode == "auto" else mode)

    if not heading:
        return new_body.rstrip("\n") + "\n"

    file_lines = retain_file_lines(block)
    result = new_body.rstrip("\n") + "\n\n" + heading
    if file_lines:
        result += "\n\n" + "\n".join(file_lines)
    return result + "\n"


def convert(text: str, mode: str = "auto") -> str:
    body, block, heading = split_citations(text)
    citations = parse_citations(block)
    if not citations:
        sys.stderr.write("warning: no citations found; nothing to convert\n")
        return text

    if mode == "auto":
        mode = detect_mode(body)
    if mode is None:
        sys.stderr.write("warning: no citation markers found; leaving file unchanged\n")
        return text
    if mode not in ("thread", "response"):
        raise ValueError("unknown mode: %s" % mode)

    if mode == "response":
        marker_re = RESPONSE_MARKER_RE
        unmatched: set[int] = set()

        def replace(match: re.Match) -> str:
            n = int(match.group(1))
            if not (1 <= n <= len(citations)):
                unmatched.add(n)
                return match.group(0)
            return "[^%d]" % n
    else:
        marker_re = THREAD_MARKER_RE
        by_range = index_by_range(citations)
        cite_to_num: dict[tuple[str, int, int], int] = {}
        next_num = 1
        unmatched: set[tuple[int, int]] = set()
        ambiguous: set[tuple[int, int]] = set()

        def replace(match: re.Match) -> str:
            nonlocal next_num
            start = int(match.group(2))
            end = int(match.group(3))
            candidates = by_range.get((start, end))
            if not candidates:
                unmatched.add((start, end))
                return match.group(0)
            if len(candidates) > 1:
                ambiguous.add((start, end))
            cite_key = citations[candidates[0]]
            if cite_key not in cite_to_num:
                cite_to_num[cite_key] = next_num
                next_num += 1
            return "[^%d]" % cite_to_num[cite_key]

    new_body = rewrite_body(body, marker_re, replace)

    if mode == "response":
        definitions = [
            "[^%d]: `%s` (L%d-%d)" % (i, cite[0], cite[1], cite[2])
            for i, cite in enumerate(citations, start=1)
        ]
    else:
        num_to_cite = {num: cite for cite, num in cite_to_num.items()}
        definitions = [
            "[^%d]: `%s` (L%d-%d)" % (num, cite[0], cite[1], cite[2])
            for num, cite in sorted(num_to_cite.items())
        ]

    for item in sorted(unmatched):
        if mode == "response":
            sys.stderr.write(
                "warning: citation [%d] has no matching entry (only %d citations); "
                "left unchanged\n" % (item, len(citations))
            )
        else:
            sys.stderr.write(
                "warning: marker %d-%d matches no citation; left unchanged\n" % item
            )
    if mode == "thread":
        for start, end in sorted(ambiguous):
            sys.stderr.write(
                "warning: marker %d-%d matches multiple citations; used the first\n"
                % (start, end)
            )

    heading = heading or "### Citations"
    return (
        new_body.rstrip("\n")
        + "\n\n"
        + heading
        + "\n\n"
        + "\n".join(definitions)
        + "\n"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert or strip DeepWiki report citations."
    )
    parser.add_argument("input", type=Path, help="DeepWiki report Markdown file.")
    parser.add_argument(
        "--output", type=Path, help="Write the result to this file instead of stdout."
    )
    parser.add_argument(
        "--in-place", action="store_true", help="Overwrite the input file."
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "thread", "response", "both"],
        default="auto",
        help="Marker format. 'both' is supported only with --action strip.",
    )
    parser.add_argument(
        "--action",
        choices=["footnotes", "strip"],
        default="footnotes",
        help="Convert citations to footnotes (default), or remove markers/excerpts.",
    )
    args = parser.parse_args()
    if args.output and args.in_place:
        parser.error("Use either --output or --in-place, not both.")
    return args


def main() -> int:
    args = parse_args()
    if args.action == "footnotes" and args.mode == "both":
        print("error: --mode both can only be used with --action strip", file=sys.stderr)
        return 2
    text = args.input.read_text(encoding="utf-8")
    result = strip(text, args.mode) if args.action == "strip" else convert(text, args.mode)

    if args.in_place:
        args.input.write_text(result, encoding="utf-8")
        print("Updated %s" % args.input, file=sys.stderr)
    elif args.output:
        args.output.write_text(result, encoding="utf-8")
        print("Wrote %s" % args.output, file=sys.stderr)
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
