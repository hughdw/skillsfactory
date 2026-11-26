#!/usr/bin/env python3
"""
Normalize citations and bottom references in Markdown converted from DOCX/PDF.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


LINK_LABEL_PART_RE = r"(?:\\\[\d+\\\]|\[\d+\]|\^\d+|\d+)"
REF_START_RE = re.compile(
    rf"(?m)^(?:\[\^?\d+\]:?\s|\[(?:{LINK_LABEL_PART_RE}(?:\s*{LINK_LABEL_PART_RE})*)\]\([^\n)]+\)\s)"
)
RAW_URL_BLOCK_RE = re.compile(r"^<?https?://\S+>?$")
CITATION_TOKEN_RE = re.compile(r"\[\\\[\d+\\\]\]|\[\[\d+\]\]|\[\^\d+\]|\[\d+\]")
CITATION_LINK_RE = re.compile(r"\[(?P<label>.*?)\]\((?P<url>[^)\n]+)\)")
CITATION_LINK_LABEL_RE = re.compile(rf"^(?:{LINK_LABEL_PART_RE}\s*)+$")
CITATION_LINK_LABEL_PARTS_RE = re.compile(LINK_LABEL_PART_RE)
CITATION_REPEAT_RE = re.compile(r"(\[\^?\d+\])(?:[ \t]*\1)+")
CODE_FENCE_SPLIT_RE = re.compile(r"(```[\s\S]*?```)", re.M)


@dataclass
class ReferenceItem:
    old_numbers: list[int]
    content: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Normalize converted Markdown citations and reference sections."
    )
    parser.add_argument("path", help="Path to the Markdown file to normalize.")
    parser.add_argument(
        "--citation-style",
        choices=("footnote", "bracket"),
        default="footnote",
        help="Emit body citations and bottom references as footnotes or bracket citations.",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite the input file instead of printing the result to stdout.",
    )
    parser.add_argument(
        "--output",
        help="Write the normalized Markdown to a separate file.",
    )
    return parser.parse_args()


def extract_citation_number(token: str) -> int | None:
    if not (token.startswith("[") and token.endswith("]")):
        return None
    inner = token[1:-1].replace("\\", "").strip()
    if inner.startswith("[") and inner.endswith("]"):
        inner = inner[1:-1].strip()
    if inner.startswith("^"):
        inner = inner[1:].strip()
    return int(inner) if inner.isdigit() else None


def extract_citation_numbers_from_link_label(label: str) -> list[int] | None:
    stripped = label.strip()
    if not CITATION_LINK_LABEL_RE.fullmatch(stripped):
        return None

    numbers: list[int] = []
    for match in CITATION_LINK_LABEL_PARTS_RE.finditer(stripped):
        part = match.group(0)
        token = f"[{part}]"
        number = extract_citation_number(token)
        if number is None:
            return None
        numbers.append(number)
    return numbers or None


def format_citation(number: int, style: str) -> str:
    return f"[^{number}]" if style == "footnote" else f"[{number}]"


def split_body_and_references(text: str) -> tuple[str, str]:
    match = REF_START_RE.search(text)
    if not match:
        raise ValueError("Could not find a bottom reference section that starts with [n] or [^n]:")
    return text[: match.start()], text[match.start() :]


def unlink_citation_links(segment: str) -> str:
    def replacer(match: re.Match[str]) -> str:
        numbers = extract_citation_numbers_from_link_label(match.group("label"))
        if numbers is None:
            return match.group(0)
        return "".join(f"[{number}]" for number in numbers)

    return CITATION_LINK_RE.sub(replacer, segment)


def transform_outside_code_fences(text: str, func) -> str:
    parts = CODE_FENCE_SPLIT_RE.split(text)
    transformed: list[str] = []
    for idx, part in enumerate(parts):
        transformed.append(part if idx % 2 else func(part))
    return "".join(transformed)


def iter_outside_code_fence_segments(text: str):
    parts = CODE_FENCE_SPLIT_RE.split(text)
    for idx, part in enumerate(parts):
        if idx % 2 == 0:
            yield part


def normalize_body(body: str, mapping: dict[int, int], style: str) -> str:
    def rewrite_segment(segment: str) -> str:
        segment = unlink_citation_links(segment)

        def token_replacer(match: re.Match[str]) -> str:
            number = extract_citation_number(match.group(0))
            if number is None:
                return match.group(0)
            new_number = mapping[number]
            return format_citation(new_number, style)

        segment = CITATION_TOKEN_RE.sub(token_replacer, segment)
        return CITATION_REPEAT_RE.sub(r"\1", segment)

    return transform_outside_code_fences(body, rewrite_segment)


def parse_reference_head(block: str) -> tuple[list[int], str]:
    block = unlink_citation_links(block.strip())
    match = re.match(r"^((?:\[\^?\d+\]:?\s*)+)(.*)$", block, flags=re.S)
    if not match:
        raise ValueError(f"Unrecognized reference block: {block!r}")
    prefix = match.group(1)
    rest = match.group(2).strip()
    numbers = [int(num) for num in re.findall(r"\[\^?(\d+)\]", prefix)]
    if not numbers:
        raise ValueError(f"No numbers found in reference block: {block!r}")
    return numbers, rest


def unwrap_url(text: str) -> str:
    text = text.strip()
    if text.startswith("<") and text.endswith(">"):
        return text[1:-1]
    return text


def parse_reference_items(ref_text: str) -> list[ReferenceItem]:
    paragraphs = [block.strip() for block in re.split(r"\n\s*\n", ref_text.strip()) if block.strip()]
    items: list[ReferenceItem] = []
    idx = 0
    while idx < len(paragraphs):
        head = paragraphs[idx]
        numbers, rest = parse_reference_head(head)
        duplicate_url = None
        if idx + 1 < len(paragraphs) and RAW_URL_BLOCK_RE.fullmatch(paragraphs[idx + 1]):
            duplicate_url = unwrap_url(paragraphs[idx + 1])
            idx += 2
        else:
            idx += 1

        rest_unwrapped = unwrap_url(rest) if rest else ""
        if duplicate_url and (not rest or rest_unwrapped == duplicate_url):
            content = duplicate_url
        elif duplicate_url:
            content = f"{rest} <{duplicate_url}>"
        else:
            content = rest

        items.append(ReferenceItem(old_numbers=numbers, content=content.strip()))
    return items


def build_reference_mapping(items: list[ReferenceItem]) -> dict[int, int]:
    mapping: dict[int, int] = {}
    for new_number, item in enumerate(items, start=1):
        for old_number in item.old_numbers:
            mapping[old_number] = new_number
    return mapping


def render_references(items: list[ReferenceItem], style: str) -> str:
    rendered: list[str] = []
    for new_number, item in enumerate(items, start=1):
        if style == "footnote":
            rendered.append(f"[^{new_number}]: {item.content}")
        else:
            rendered.append(f"[{new_number}] {item.content}")
    return "\n\n".join(rendered) + "\n"


def normalize_markdown(text: str, style: str) -> str:
    body, ref_text = split_body_and_references(text)
    items = parse_reference_items(ref_text)
    mapping = build_reference_mapping(items)
    cleaned_segments = (
        unlink_citation_links(segment) for segment in iter_outside_code_fence_segments(body)
    )
    body_numbers = {
        extract_citation_number(match.group(0))
        for segment in cleaned_segments
        for match in CITATION_TOKEN_RE.finditer(segment)
    }
    body_numbers.discard(None)
    missing = sorted(number for number in body_numbers if number not in mapping)
    if missing:
        raise ValueError(f"Body citations missing from reference mapping: {missing}")

    normalized_body = normalize_body(body, mapping, style).rstrip()
    normalized_refs = render_references(items, style)
    return normalized_body + "\n\n" + normalized_refs


def write_output(text: str, source: Path, args: argparse.Namespace) -> None:
    if args.in_place and args.output:
        raise ValueError("Use either --in-place or --output, not both.")
    if args.in_place:
        source.write_text(text)
        return
    if args.output:
        Path(args.output).write_text(text)
        return
    sys.stdout.write(text)


def main() -> int:
    args = parse_args()
    source = Path(args.path)
    text = source.read_text()
    normalized = normalize_markdown(text, args.citation_style)
    write_output(normalized, source, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
