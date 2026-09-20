#!/usr/bin/env python3
"""Remove private export tags such as cite/entity spans from Markdown."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


CODE_FENCE_SPLIT_RE = re.compile(r"(```[\s\S]*?```)", re.M)
EXPORT_TAG_RE = re.compile(r"(?P<kind>[a-zA-Z0-9_-]+)(?P<payload>.*?)", re.S)
ENTITY_LABEL_FALLBACK_RE = re.compile(r'^\[\s*"[^"]*"\s*,\s*"([^"]+)"')


@dataclass
class CleanupStats:
    removed_cite: int = 0
    unwrapped_entity: int = 0
    removed_unknown: int = 0
    kept_unknown: int = 0
    unknown_kinds: Counter[str] = field(default_factory=Counter)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Remove private Markdown export tags such as cite/entity spans while "
            "preserving readable entity labels."
        )
    )
    parser.add_argument("path", type=Path, help="Markdown file to clean.")
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite the input file instead of printing the result to stdout.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Write cleaned Markdown to this path instead of stdout.",
    )
    parser.add_argument(
        "--drop-unknown",
        action="store_true",
        help="Delete unknown export tag kinds instead of leaving them for review.",
    )
    parser.add_argument(
        "--include-code-blocks",
        action="store_true",
        help="Also clean fenced code blocks. Default behavior leaves them untouched.",
    )
    args = parser.parse_args()
    if args.in_place and args.output:
        parser.error("Use either --in-place or --output, not both.")
    return args


def extract_entity_label(payload: str) -> str | None:
    payload = payload.strip()
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        match = ENTITY_LABEL_FALLBACK_RE.match(payload)
        return match.group(1) if match else None

    if isinstance(data, list) and len(data) >= 2 and isinstance(data[1], str) and data[1]:
        return data[1]
    return None


def clean_segment(segment: str, stats: CleanupStats, drop_unknown: bool) -> str:
    def replacer(match: re.Match[str]) -> str:
        kind = match.group("kind")
        payload = match.group("payload")

        if kind == "cite":
            stats.removed_cite += 1
            return ""

        if kind == "entity":
            label = extract_entity_label(payload)
            if label is not None:
                stats.unwrapped_entity += 1
                return label
            stats.unknown_kinds["entity"] += 1
            if drop_unknown:
                stats.removed_unknown += 1
                return ""
            stats.kept_unknown += 1
            return match.group(0)

        stats.unknown_kinds[kind] += 1
        if drop_unknown:
            stats.removed_unknown += 1
            return ""
        stats.kept_unknown += 1
        return match.group(0)

    return EXPORT_TAG_RE.sub(replacer, segment)


def clean_text(text: str, drop_unknown: bool, include_code_blocks: bool) -> tuple[str, CleanupStats]:
    stats = CleanupStats()

    if include_code_blocks:
        return clean_segment(text, stats, drop_unknown), stats

    parts = CODE_FENCE_SPLIT_RE.split(text)
    cleaned_parts: list[str] = []
    for idx, part in enumerate(parts):
        cleaned_parts.append(part if idx % 2 else clean_segment(part, stats, drop_unknown))
    return "".join(cleaned_parts), stats


def write_output(text: str, source: Path, args: argparse.Namespace) -> None:
    if args.in_place:
        source.write_text(text, encoding="utf-8")
        return
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        return
    sys.stdout.write(text)


def format_summary(stats: CleanupStats, source: Path, args: argparse.Namespace) -> str:
    parts = [
        f"Cleaned {source}",
        f"removed_cite={stats.removed_cite}",
        f"unwrapped_entity={stats.unwrapped_entity}",
        f"removed_unknown={stats.removed_unknown}",
        f"kept_unknown={stats.kept_unknown}",
    ]
    if stats.unknown_kinds:
        detail = ", ".join(f"{kind}:{count}" for kind, count in sorted(stats.unknown_kinds.items()))
        parts.append(f"unknown_kinds={detail}")
    if args.in_place:
        parts.append("mode=in-place")
    elif args.output:
        parts.append(f"mode=output:{args.output}")
    else:
        parts.append("mode=stdout")
    return " | ".join(parts)


def main() -> int:
    args = parse_args()
    source = args.path
    text = source.read_text(encoding="utf-8")
    cleaned, stats = clean_text(
        text=text,
        drop_unknown=args.drop_unknown,
        include_code_blocks=args.include_code_blocks,
    )
    write_output(cleaned, source, args)
    print(format_summary(stats, source, args), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
