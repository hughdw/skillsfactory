#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+")
LIST_ITEM_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
LINK_DEF_RE = re.compile(r"^\[(\^?\d+)\]:\s*(.+)$")
INLINE_NAMED_REF_RE = re.compile(r"\[[^\]]+\]\[(\d+)\]")
INLINE_FOOTNOTE_RE = re.compile(r"\[\^(\d+)\]")
INLINE_BARE_REF_RE = re.compile(r"(?<![\[\]])\[(\d+)\](?![\]:(])")
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
TOKEN_RE = re.compile(r"[a-z0-9_./:-]+|[\u4e00-\u9fff]+")
OUTPUT_BASENAMES = {
    "kb-structured-draft.md",
    "kb-references.md",
    "kb-cited-draft.md",
    "kb-standardized-draft.md",
    "kb-final.md",
    "merge-report.md",
    "metadata.md",
    "faq.md",
    "glossary.md",
}


@dataclass(frozen=True)
class Candidate:
    doc_name: str
    line_no: int
    text: str


@dataclass(frozen=True)
class DraftItem:
    line_no: int
    text: str
    kind: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate that kb-structured-draft.md only contains source-traceable content."
    )
    parser.add_argument(
        "doc_dir",
        type=Path,
        help="Directory containing source markdown files and kb-structured-draft.md",
    )
    parser.add_argument(
        "--draft",
        type=Path,
        help="Path to kb-structured-draft.md; defaults to <doc_dir>/kb-structured-draft.md",
    )
    parser.add_argument(
        "--sources",
        nargs="*",
        help="Explicit source markdown filenames; defaults to all non-output markdown files in the directory",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=0.78,
        help="Minimum similarity score to treat a draft item as source-traceable",
    )
    parser.add_argument(
        "--min-length",
        type=int,
        default=8,
        help="Skip very short non-heading fragments shorter than this many normalized characters",
    )
    return parser.parse_args()


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    text = MARKDOWN_LINK_RE.sub(r"\1", text)
    text = INLINE_NAMED_REF_RE.sub("", text)
    text = INLINE_FOOTNOTE_RE.sub("", text)
    text = INLINE_BARE_REF_RE.sub("", text)
    text = text.replace("**", "").replace("__", "").replace("*", "")
    text = text.replace("`", "").replace(">", "")
    text = text.replace('"', "").replace("“", "").replace("”", "")
    text = text.replace("‘", "").replace("’", "")
    text = text.replace("（", "(").replace("）", ")")
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def similarity(a: str, b: str) -> float:
    norm_a = normalize_text(a)
    norm_b = normalize_text(b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0
    if len(norm_a) >= 12 and norm_a in norm_b:
        return 0.97
    if len(norm_b) >= 12 and norm_b in norm_a:
        return 0.97
    tokens_a = set(TOKEN_RE.findall(norm_a))
    tokens_b = set(TOKEN_RE.findall(norm_b))
    if not tokens_a or not tokens_b:
        return 0.0
    overlap = len(tokens_a & tokens_b)
    return 2 * overlap / (len(tokens_a) + len(tokens_b))


def split_sentences(text: str) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    for index, char in enumerate(text):
        current.append(char)
        if char not in "。！？!?.":
            continue
        prev_char = text[index - 1] if index > 0 else ""
        next_char = text[index + 1] if index + 1 < len(text) else ""
        if char == "." and (
            (prev_char.isdigit() and next_char.isdigit())
            or (prev_char.isalpha() and next_char.isalpha())
        ):
            continue
        sentence = normalize_whitespace("".join(current))
        if sentence:
            parts.append(sentence)
        current = []
    trailing = normalize_whitespace("".join(current))
    if trailing:
        parts.append(trailing)
    return parts


def sentence_windows(sentences: list[str], max_window_size: int = 3) -> Iterable[str]:
    for start in range(len(sentences)):
        for size in range(1, max_window_size + 1):
            end = start + size
            if end > len(sentences):
                break
            yield normalize_whitespace(" ".join(sentences[start:end]))


def cleaned_content(line: str) -> str:
    line = line.rstrip("\n")
    if HEADING_RE.match(line):
        return ""
    if LINK_DEF_RE.match(line):
        return ""
    list_match = LIST_ITEM_RE.match(line)
    if list_match:
        return normalize_whitespace(list_match.group(3))
    return normalize_whitespace(line)


def paragraph_blocks(lines: list[str]) -> Iterable[tuple[int, str]]:
    start_line = 0
    buffer: list[str] = []
    in_code_fence = False
    for index, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            if buffer:
                yield start_line, normalize_whitespace(" ".join(buffer))
                buffer = []
            continue
        if in_code_fence:
            continue
        if not stripped:
            if buffer:
                yield start_line, normalize_whitespace(" ".join(buffer))
                buffer = []
            continue
        if HEADING_RE.match(raw_line) or LIST_ITEM_RE.match(raw_line) or LINK_DEF_RE.match(raw_line):
            if buffer:
                yield start_line, normalize_whitespace(" ".join(buffer))
                buffer = []
            continue
        if not buffer:
            start_line = index
        buffer.append(stripped)
    if buffer:
        yield start_line, normalize_whitespace(" ".join(buffer))


def parse_source_candidates(path: Path) -> list[Candidate]:
    lines = path.read_text(encoding="utf-8").splitlines()
    candidates: list[Candidate] = []
    seen: set[tuple[int, str]] = set()

    def add_candidate(line_no: int, text: str) -> None:
        cleaned = normalize_whitespace(text)
        normalized = normalize_text(cleaned)
        if not normalized:
            return
        key = (line_no, normalized)
        if key in seen:
            return
        seen.add(key)
        candidates.append(Candidate(doc_name=path.name, line_no=line_no, text=cleaned))

    for index, line in enumerate(lines, start=1):
        text = cleaned_content(line)
        if text:
            add_candidate(index, text)
            for sentence in split_sentences(text):
                add_candidate(index, sentence)

    for line_no, block in paragraph_blocks(lines):
        add_candidate(line_no, block)
        sentences = split_sentences(block)
        for window in sentence_windows(sentences):
            add_candidate(line_no, window)

    return candidates


def parse_draft_items(path: Path, min_length: int) -> list[DraftItem]:
    lines = path.read_text(encoding="utf-8").splitlines()
    items: list[DraftItem] = []
    seen: set[tuple[int, str]] = set()

    def add_item(line_no: int, text: str, kind: str) -> None:
        cleaned = normalize_whitespace(text)
        normalized = normalize_text(cleaned)
        if len(normalized) < min_length:
            return
        key = (line_no, normalized)
        if key in seen:
            return
        seen.add(key)
        items.append(DraftItem(line_no=line_no, text=cleaned, kind=kind))

    for index, line in enumerate(lines, start=1):
        if HEADING_RE.match(line) or LINK_DEF_RE.match(line):
            continue
        list_match = LIST_ITEM_RE.match(line)
        if list_match:
            text = normalize_whitespace(list_match.group(3))
            if text:
                add_item(index, text, "list")

    for line_no, block in paragraph_blocks(lines):
        for sentence in split_sentences(block):
            add_item(line_no, sentence, "sentence")

    return items


def default_source_names(doc_dir: Path) -> list[str]:
    return sorted(
        path.name
        for path in doc_dir.glob("*.md")
        if path.name not in OUTPUT_BASENAMES
    )


def best_candidate(item: DraftItem, candidates: list[Candidate]) -> tuple[Candidate | None, float]:
    best: Candidate | None = None
    best_score = 0.0
    for candidate in candidates:
        score = similarity(item.text, candidate.text)
        if score > best_score:
            best = candidate
            best_score = score
    return best, best_score


def validate(
    draft_items: list[DraftItem],
    source_candidates: list[Candidate],
    min_score: float,
) -> tuple[list[str], bool]:
    issues: list[str] = []
    for item in draft_items:
        candidate, score = best_candidate(item, source_candidates)
        if candidate and score >= min_score:
            continue
        if candidate:
            issues.append(
                "  - 无法程序回指的结构稿内容："
                f" line {item.line_no} ({item.kind}) "
                f'draft="{item.text}" '
                f'best_source={candidate.doc_name}:{candidate.line_no} score={score:.2f} '
                f'source="{candidate.text}"'
            )
        else:
            issues.append(
                "  - 无法程序回指的结构稿内容："
                f" line {item.line_no} ({item.kind}) "
                f'draft="{item.text}"'
            )
    return issues, bool(issues)


def main() -> int:
    args = parse_args()
    doc_dir = args.doc_dir.resolve()
    draft_path = (args.draft or (doc_dir / "kb-structured-draft.md")).resolve()

    if not doc_dir.is_dir():
        print(f"error: doc_dir does not exist: {doc_dir}", file=sys.stderr)
        return 2
    if not draft_path.is_file():
        print(f"error: structured draft does not exist: {draft_path}", file=sys.stderr)
        return 2

    source_names = args.sources or default_source_names(doc_dir)
    if not source_names:
        print("error: no source markdown files found", file=sys.stderr)
        return 2

    source_paths = [doc_dir / name for name in source_names]
    missing_files = [path for path in source_paths if not path.is_file()]
    if missing_files:
        for path in missing_files:
            print(f"error: source file does not exist: {path}", file=sys.stderr)
        return 2

    source_candidates: list[Candidate] = []
    for source_path in source_paths:
        source_candidates.extend(parse_source_candidates(source_path))

    draft_items = parse_draft_items(draft_path, args.min_length)
    print(
        f"Checking {draft_path.name} against {len(source_paths)} source document(s) "
        f"with {len(draft_items)} draft item(s)"
    )
    issues, has_issues = validate(draft_items, source_candidates, args.min_score)
    if has_issues:
        print("kb-structured-draft.md: FAIL")
        print("\n".join(issues))
        print(f"\nValidation failed: {len(issues)} draft item(s) could not be traced back to source docs.")
        return 1

    print("kb-structured-draft.md: OK")
    print("Validation passed: all checked draft sentences and list items matched source content.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
