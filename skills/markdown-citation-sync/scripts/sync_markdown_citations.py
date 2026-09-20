#!/usr/bin/env python3
"""Sync inline Markdown footnote citations from a reference draft into a target draft."""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import unicodedata
from pathlib import Path

INLINE_CITATION_RE = re.compile(r"\[\^\d+\]")
FOOTNOTE_DEF_RE = re.compile(r"(?m)^\[\^\d+\]:")
TRANSLATE_CHARS = {
    "“": '"',
    "”": '"',
    "‘": "'",
    "’": "'",
    "–": "-",
    "—": "-",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Copy inline [^n] citation tags and bottom footnote definitions from "
            "a reference Markdown file into a cleaned companion draft."
        )
    )
    parser.add_argument("source", type=Path, help="Reference Markdown with citations.")
    parser.add_argument("target", type=Path, help="Target Markdown missing citations.")
    parser.add_argument(
        "--output",
        type=Path,
        help="Write the merged Markdown to this path instead of stdout.",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite the target file with the merged Markdown.",
    )
    parser.add_argument(
        "--lookahead",
        type=int,
        default=120,
        help="Maximum number of target lines to scan ahead while matching.",
    )
    parser.add_argument(
        "--fuzzy-threshold",
        type=float,
        default=0.86,
        help="Minimum SequenceMatcher ratio for fallback line matching.",
    )
    args = parser.parse_args()
    if args.output and args.in_place:
        parser.error("Use either --output or --in-place, not both.")
    return args


def split_body_and_refs(text: str) -> tuple[str, str]:
    match = FOOTNOTE_DEF_RE.search(text)
    if not match:
        return text.rstrip("\n"), ""
    body = text[: match.start()].rstrip("\n")
    refs = text[match.start() :].strip("\n")
    return body, refs


def normalize_char(ch: str) -> str:
    ch = unicodedata.normalize("NFKC", ch)
    return TRANSLATE_CHARS.get(ch, ch)


def strip_list_prefix(text: str) -> str:
    return re.sub(r"^\s*(?:\d+[\.)]|[-*])\s*", "", text)


def build_normalized_map(raw: str, remove_citations: bool) -> tuple[str, list[int]]:
    normalized: list[str] = []
    boundaries = [0]
    index = 0
    prev_space = False

    while index < len(raw):
        if remove_citations and raw.startswith("[^", index):
            match = INLINE_CITATION_RE.match(raw, index)
            if match:
                index = match.end()
                continue

        if raw[index] == "\\" and index + 1 < len(raw) and raw[index + 1] in "()[]":
            index += 1
            continue

        ch = raw[index]
        if ch.isspace():
            end = index
            while end < len(raw) and raw[end].isspace():
                end += 1
            if normalized and not prev_space:
                normalized.append(" ")
                boundaries.append(end)
            prev_space = True
            index = end
            continue

        prev_space = False
        for out_ch in normalize_char(ch):
            normalized.append(out_ch)
            boundaries.append(index + 1)
        index += 1

    while normalized and normalized[-1] == " ":
        normalized.pop()
        boundaries.pop()

    return "".join(normalized), boundaries


def normalize_text(raw: str) -> str:
    return build_normalized_map(raw, remove_citations=True)[0]


def map_source_lines_to_target(
    source_lines: list[str],
    target_lines: list[str],
    lookahead: int,
    fuzzy_threshold: float,
) -> dict[int, int]:
    target_index = 0
    line_map: dict[int, int] = {}

    for source_index, source_line in enumerate(source_lines):
        if not INLINE_CITATION_RE.search(source_line):
            continue

        target = normalize_text(strip_list_prefix(source_line)).strip()
        found_index: int | None = None

        for candidate_index in range(target_index, len(target_lines)):
            candidate = normalize_text(strip_list_prefix(target_lines[candidate_index])).strip()
            if candidate == target:
                found_index = candidate_index
                target_index = candidate_index + 1
                break

        if found_index is None:
            best_score = -1.0
            best_index: int | None = None
            stop_at = min(len(target_lines), target_index + lookahead)
            for candidate_index in range(target_index, stop_at):
                candidate = normalize_text(strip_list_prefix(target_lines[candidate_index])).strip()
                score = difflib.SequenceMatcher(None, target, candidate).ratio()
                if score > best_score:
                    best_score = score
                    best_index = candidate_index

            if best_index is not None and best_score >= fuzzy_threshold:
                found_index = best_index
                target_index = best_index + 1
            else:
                raise ValueError(
                    "Could not map citation-bearing source line to target:\n"
                    f"source line {source_index + 1}: {source_line}"
                )

        line_map[source_index] = found_index

    return line_map


def place_citations(source_line: str, target_line: str) -> str:
    parts = re.split(r"(\[\^\d+\])", source_line)
    text_parts = parts[::2]
    citations = parts[1::2]
    target_normalized, boundaries = build_normalized_map(target_line, remove_citations=False)
    search_start = 0
    insertions: list[tuple[int, str]] = []

    for index, citation in enumerate(citations):
        raw_segment = text_parts[index]
        segment_variants = [normalize_text(raw_segment)]
        if index == 0:
            stripped = normalize_text(strip_list_prefix(raw_segment))
            if stripped and stripped not in segment_variants:
                segment_variants.append(stripped)

        found = False
        for variant in segment_variants:
            position = target_normalized.find(variant, search_start)
            if position == -1:
                continue
            insertions.append((boundaries[position + len(variant)], citation))
            search_start = position + len(variant)
            found = True
            break

        if found:
            continue

        is_last_citation = index == len(citations) - 1 and not text_parts[index + 1]
        if is_last_citation:
            insertions.append((len(target_line), citation))
            search_start = len(target_normalized)
            continue

        raise ValueError(
            "Could not place citation inside matched target line:\n"
            f"source: {source_line}\n"
            f"target: {target_line}"
        )

    output: list[str] = []
    cursor = 0
    for raw_position, citation in sorted(insertions, key=lambda item: item[0]):
        output.append(target_line[cursor:raw_position])
        output.append(citation)
        cursor = raw_position
    output.append(target_line[cursor:])
    return "".join(output)


def merge_markdown(source_text: str, target_text: str, lookahead: int, fuzzy_threshold: float) -> str:
    source_body, source_refs = split_body_and_refs(source_text)
    if not source_refs:
        raise ValueError("Source Markdown does not contain a bottom footnote definition block.")

    target_body, _target_refs = split_body_and_refs(target_text)
    target_body = INLINE_CITATION_RE.sub("", target_body)
    source_lines = source_body.splitlines()
    target_lines = target_body.splitlines()

    line_map = map_source_lines_to_target(
        source_lines=source_lines,
        target_lines=target_lines,
        lookahead=lookahead,
        fuzzy_threshold=fuzzy_threshold,
    )

    merged_lines = target_lines[:]
    for source_index, target_index in sorted(line_map.items(), reverse=True):
        merged_lines[target_index] = place_citations(
            source_line=source_lines[source_index],
            target_line=merged_lines[target_index],
        )

    merged_body = "\n".join(merged_lines).rstrip("\n")
    return f"{merged_body}\n\n{source_refs.rstrip()}\n"


def write_output(content: str, args: argparse.Namespace) -> None:
    if args.in_place:
        args.target.write_text(content)
        print(f"Updated {args.target}", file=sys.stderr)
        return

    if args.output:
        args.output.write_text(content)
        print(f"Wrote {args.output}", file=sys.stderr)
        return

    sys.stdout.write(content)


def main() -> int:
    args = parse_args()
    source_text = args.source.read_text()
    target_text = args.target.read_text()

    merged = merge_markdown(
        source_text=source_text,
        target_text=target_text,
        lookahead=args.lookahead,
        fuzzy_threshold=args.fuzzy_threshold,
    )

    write_output(merged, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
