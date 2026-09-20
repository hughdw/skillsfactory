#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

INLINE_NAMED_REF_RE = re.compile(r"\[[^\]]+\]\[(\d+)\]")
INLINE_FOOTNOTE_RE = re.compile(r"\[\^(\d+)\]")
INLINE_BARE_REF_RE = re.compile(r"(?<![\[\]])\[(\d+)\](?![\]:(])")
LINK_DEF_RE = re.compile(r"^\[(\^?\d+)\]:\s*(.+)$")
LIST_ITEM_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")
ENTRY_RE = re.compile(r'^- `\[(\^?\d+)\]` -> "(.*)"\s*$')
LINK_ENTRY_RE = re.compile(r'^- `\[(\^?\d+)\]:\s*(.+)`\s*$')
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
TRAILING_REF_RE = re.compile(r"\s*\((?:\[[^\]]+\]\[\d+\]|\[\^\d+\]|\[\d+\])\)\s*$|\s*(?:\[[^\]]+\]\[\d+\]|\[\^\d+\]|\[\d+\])\s*$")
SENTENCE_BREAK_RE = re.compile(r"[。！？!?]")
TOKEN_RE = re.compile(r"[a-z0-9_./:-]+|[\u4e00-\u9fff]+")
OUTPUT_BASENAMES = {
    "kb-references.md",
    "kb-structured-draft.md",
    "kb-standardized-draft.md",
    "kb-final.md",
    "merge-report.md",
    "faq.md",
    "metadata.md",
    "glossary.md",
}


@dataclass
class SourceOccurrence:
    doc_name: str
    label: str
    line_no: int
    raw_line: str
    context: str


@dataclass
class LinkDefinition:
    doc_name: str
    label: str
    line_no: int
    value: str


@dataclass
class KbEntry:
    doc_name: str
    label: str
    line_no: int
    context: str


@dataclass
class KbDocSection:
    entries: list[KbEntry]
    links: list[LinkDefinition]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate that kb-references.md preserves every source citation context."
    )
    parser.add_argument(
        "doc_dir",
        type=Path,
        help="Directory containing source markdown files and kb-references.md",
    )
    parser.add_argument(
        "--references",
        type=Path,
        help="Path to kb-references.md; defaults to <doc_dir>/kb-references.md",
    )
    parser.add_argument(
        "--sources",
        nargs="*",
        help="Explicit source markdown filenames to validate; defaults to doc sections in kb-references.md or all non-output markdown files in the directory",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=0.72,
        help="Minimum similarity score for a source context and kb entry to be considered a match",
    )
    return parser.parse_args()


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


def normalize_link_value(text: str) -> str:
    text = MARKDOWN_LINK_RE.sub(r"\2", text)
    text = text.replace('\\"', '"')
    return normalize_whitespace(text)


def similarity(a: str, b: str) -> float:
    norm_a = normalize_text(a)
    norm_b = normalize_text(b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0
    if len(norm_a) >= 12 and norm_a in norm_b:
        return 0.96
    if len(norm_b) >= 12 and norm_b in norm_a:
        return 0.96
    tokens_a = set(TOKEN_RE.findall(norm_a))
    tokens_b = set(TOKEN_RE.findall(norm_b))
    if not tokens_a or not tokens_b:
        return 0.0
    overlap = len(tokens_a & tokens_b)
    return 2 * overlap / (len(tokens_a) + len(tokens_b))


def clean_list_text(text: str) -> str:
    text = MARKDOWN_LINK_RE.sub(r"\1", text)
    text = TRAILING_REF_RE.sub("", text)
    return normalize_whitespace(text.strip())


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def iter_sentence_break_positions(text: str) -> Iterable[int]:
    for index, char in enumerate(text):
        if char in "。！？!?":
            yield index
            continue
        if char != ".":
            continue
        prev_char = text[index - 1] if index > 0 else ""
        next_char = text[index + 1] if index + 1 < len(text) else ""
        if prev_char.isdigit() and next_char.isdigit():
            continue
        if prev_char.isalpha() and next_char.isalpha():
            continue
        yield index


def extract_sentence(line: str, match_start: int, match_end: int) -> str:
    start = 0
    end = len(line)
    for candidate_start in iter_sentence_break_positions(line):
        candidate_end = candidate_start + 1
        if candidate_end <= match_start:
            start = candidate_end
        elif candidate_start >= match_end:
            end = candidate_end
            break
    sentence = line[start:end]
    sentence = MARKDOWN_LINK_RE.sub(r"\1", sentence)
    sentence = TRAILING_REF_RE.sub("", sentence)
    sentence = normalize_whitespace(sentence)
    if sentence:
        return sentence

    prefix = re.sub(r"[\s(（]+$", "", line[:match_start])
    prefix = MARKDOWN_LINK_RE.sub(r"\1", prefix)
    prefix = TRAILING_REF_RE.sub("", prefix)
    if prefix and any(candidate == len(prefix) - 1 for candidate in iter_sentence_break_positions(prefix)):
        prefix = prefix[:-1].rstrip()
        previous_break = -1
        for candidate in iter_sentence_break_positions(prefix):
            previous_break = candidate + 1
        if previous_break >= 0:
            prefix = prefix[previous_break:].strip()
    else:
        last_break = -1
        for candidate in iter_sentence_break_positions(prefix):
            last_break = candidate + 1
        if last_break >= 0:
            prefix = prefix[last_break:].strip()
    return normalize_whitespace(prefix)


def find_parent_list_context(lines: list[str], index: int, indent: int) -> str:
    for cursor in range(index - 1, -1, -1):
        line = lines[cursor].rstrip("\n")
        if not line.strip():
            continue
        list_match = LIST_ITEM_RE.match(line)
        if list_match:
            parent_indent = len(list_match.group(1))
            if parent_indent < indent:
                return clean_list_text(list_match.group(3))
            continue
        if len(line) - len(line.lstrip(" ")) < indent and line.strip().endswith(("：", ":")):
            return clean_list_text(line.strip())
        if line.lstrip().startswith("#"):
            break
    return ""


def collect_previous_sibling_titles(lines: list[str], index: int, indent: int) -> list[str]:
    titles: list[str] = []
    cursor = index - 1
    while cursor >= 0:
        line = lines[cursor].rstrip("\n")
        if not line.strip():
            break
        list_match = LIST_ITEM_RE.match(line)
        if not list_match:
            break
        sibling_indent = len(list_match.group(1))
        if sibling_indent < indent:
            break
        if sibling_indent > indent:
            cursor -= 1
            continue
        item_text = clean_list_text(list_match.group(3))
        title = item_text
        for separator in ("：", ":"):
            if separator in item_text:
                title = item_text.split(separator, 1)[0].strip()
                break
        titles.append(title)
        cursor -= 1
    titles.reverse()
    return titles


def build_list_context(lines: list[str], index: int, current_text: str) -> str:
    list_match = LIST_ITEM_RE.match(lines[index].rstrip("\n"))
    if not list_match:
        return current_text
    is_term_with_description = bool(re.search(r"`?[^`]+`?\s*[：:]", current_text))
    if not is_term_with_description:
        return current_text
    indent = len(list_match.group(1))
    parent = find_parent_list_context(lines, index, indent)
    sibling_titles = collect_previous_sibling_titles(lines, index, indent)
    parts: list[str] = []
    if parent:
        parts.append(parent)
    if sibling_titles:
        parts.append("/".join(title for title in sibling_titles if title))
    parts.append(current_text)
    return normalize_whitespace("；".join(part for part in parts if part))


def iter_inline_refs(line: str) -> Iterable[re.Match[str]]:
    seen: set[tuple[int, int, str]] = set()
    for pattern in (INLINE_NAMED_REF_RE, INLINE_FOOTNOTE_RE, INLINE_BARE_REF_RE):
        for match in pattern.finditer(line):
            key = (match.start(), match.end(), match.group(1))
            if key not in seen:
                seen.add(key)
                yield match


def parse_source_doc(path: Path) -> tuple[list[SourceOccurrence], list[LinkDefinition]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    occurrences: list[SourceOccurrence] = []
    link_defs: list[LinkDefinition] = []
    for index, line in enumerate(lines):
        line_no = index + 1
        link_match = LINK_DEF_RE.match(line)
        if link_match:
            link_defs.append(
                LinkDefinition(
                    doc_name=path.name,
                    label=link_match.group(1).removeprefix("^"),
                    line_no=line_no,
                    value=normalize_link_value(link_match.group(2)),
                )
            )
            continue

        list_match = LIST_ITEM_RE.match(line)
        for match in iter_inline_refs(line):
            context = (
                build_list_context(lines, index, clean_list_text(list_match.group(3)))
                if list_match
                else extract_sentence(line, match.start(), match.end())
            )
            occurrences.append(
                SourceOccurrence(
                    doc_name=path.name,
                    label=match.group(1),
                    line_no=line_no,
                    raw_line=line,
                    context=context,
                )
            )
    return occurrences, link_defs


def parse_kb_references(path: Path) -> dict[str, KbDocSection]:
    sections: dict[str, KbDocSection] = {}
    current_doc: str | None = None
    current_mode: str | None = None
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        section_match = SECTION_RE.match(line)
        if section_match:
            current_doc = section_match.group(1).strip()
            sections.setdefault(current_doc, KbDocSection(entries=[], links=[]))
            current_mode = None
            continue
        if line.strip() == "### 引用标签 -> 上下文":
            current_mode = "entries"
            continue
        if line.strip() == "### 底部链接":
            current_mode = "links"
            continue
        if not current_doc or not current_mode:
            continue

        if current_mode == "entries":
            entry_match = ENTRY_RE.match(line)
            if entry_match:
                sections[current_doc].entries.append(
                    KbEntry(
                        doc_name=current_doc,
                        label=entry_match.group(1).removeprefix("^"),
                        line_no=line_no,
                        context=entry_match.group(2),
                    )
                )
            continue

        if current_mode == "links":
            link_match = LINK_ENTRY_RE.match(line)
            if link_match:
                sections[current_doc].links.append(
                    LinkDefinition(
                        doc_name=current_doc,
                        label=link_match.group(1).removeprefix("^"),
                        line_no=line_no,
                        value=normalize_link_value(link_match.group(2)),
                    )
                )
    return sections


def default_source_names(doc_dir: Path, sections: dict[str, KbDocSection]) -> list[str]:
    if sections:
        return sorted(name for name in sections if (doc_dir / name).exists())
    return sorted(
        path.name
        for path in doc_dir.glob("*.md")
        if path.name not in OUTPUT_BASENAMES
    )


def count_by_label(items: Iterable[SourceOccurrence | KbEntry | LinkDefinition]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        counts[item.label] = counts.get(item.label, 0) + 1
    return counts


def match_entries(
    occurrences: list[SourceOccurrence],
    entries: list[KbEntry],
    min_score: float,
) -> tuple[list[tuple[SourceOccurrence, KbEntry, float]], list[SourceOccurrence], list[KbEntry]]:
    candidates: list[tuple[float, int, int]] = []
    for occ_index, occurrence in enumerate(occurrences):
        for entry_index, entry in enumerate(entries):
            if occurrence.label != entry.label:
                continue
            score = similarity(occurrence.context, entry.context)
            if score >= min_score:
                candidates.append((score, occ_index, entry_index))
    candidates.sort(reverse=True)

    matched_occurrences: set[int] = set()
    matched_entries: set[int] = set()
    matches: list[tuple[SourceOccurrence, KbEntry, float]] = []
    for score, occ_index, entry_index in candidates:
        if occ_index in matched_occurrences or entry_index in matched_entries:
            continue
        matched_occurrences.add(occ_index)
        matched_entries.add(entry_index)
        matches.append((occurrences[occ_index], entries[entry_index], score))

    missing_occurrences = [
        occurrence
        for index, occurrence in enumerate(occurrences)
        if index not in matched_occurrences
    ]
    extra_entries = [
        entry
        for index, entry in enumerate(entries)
        if index not in matched_entries
    ]
    return matches, missing_occurrences, extra_entries


def best_entry_for_occurrence(occurrence: SourceOccurrence, entries: list[KbEntry]) -> tuple[KbEntry | None, float]:
    best_entry = None
    best_score = 0.0
    for entry in entries:
        if occurrence.label != entry.label:
            continue
        score = similarity(occurrence.context, entry.context)
        if score > best_score:
            best_entry = entry
            best_score = score
    return best_entry, best_score


def best_occurrence_for_entry(entry: KbEntry, occurrences: list[SourceOccurrence]) -> tuple[SourceOccurrence | None, float]:
    best_occurrence = None
    best_score = 0.0
    for occurrence in occurrences:
        if occurrence.label != entry.label:
            continue
        score = similarity(occurrence.context, entry.context)
        if score > best_score:
            best_occurrence = occurrence
            best_score = score
    return best_occurrence, best_score


def validate_doc(
    source_path: Path,
    kb_section: KbDocSection | None,
    min_score: float,
) -> tuple[list[str], bool]:
    occurrences, link_defs = parse_source_doc(source_path)
    entries = kb_section.entries if kb_section else []
    kb_links = kb_section.links if kb_section else []
    problems: list[str] = []

    if len(occurrences) != len(entries):
        problems.append(
            f"  - 正文引用数量不一致：source={len(occurrences)}，kb={len(entries)}"
        )

    source_counts = count_by_label(occurrences)
    entry_counts = count_by_label(entries)
    all_labels = sorted(set(source_counts) | set(entry_counts), key=lambda value: int(value))
    for label in all_labels:
        if source_counts.get(label, 0) != entry_counts.get(label, 0):
            problems.append(
                f"  - 标签 [{label}] 数量不一致：source={source_counts.get(label, 0)}，kb={entry_counts.get(label, 0)}"
            )

    _, missing_occurrences, extra_entries = match_entries(occurrences, entries, min_score)
    for occurrence in missing_occurrences:
        best_entry, best_score = best_entry_for_occurrence(occurrence, entries)
        if best_entry:
            problems.append(
                "  - 缺失或错位的正文引用："
                f" line {occurrence.line_no} [{occurrence.label}] "
                f'source="{occurrence.context}" '
                f'best_kb=line {best_entry.line_no} score={best_score:.2f} '
                f'kb="{best_entry.context}"'
            )
        else:
            problems.append(
                "  - 缺失正文引用："
                f" line {occurrence.line_no} [{occurrence.label}] "
                f'source="{occurrence.context}"'
            )

    for entry in extra_entries:
        best_occurrence, best_score = best_occurrence_for_entry(entry, occurrences)
        if best_occurrence:
            problems.append(
                "  - 多余或错位的 kb 条目："
                f" kb line {entry.line_no} [{entry.label}] "
                f'kb="{entry.context}" '
                f'best_source=line {best_occurrence.line_no} score={best_score:.2f} '
                f'source="{best_occurrence.context}"'
            )
        else:
            problems.append(
                "  - 多余 kb 条目："
                f" kb line {entry.line_no} [{entry.label}] "
                f'kb="{entry.context}"'
            )

    source_links = {item.label: item for item in link_defs}
    kb_link_map = {item.label: item for item in kb_links}
    all_link_labels = sorted(set(source_links) | set(kb_link_map), key=lambda value: int(value))
    for label in all_link_labels:
        source_link = source_links.get(label)
        kb_link = kb_link_map.get(label)
        if source_link is None:
            problems.append(f"  - kb 多出底部链接 [{label}]：kb line {kb_link.line_no}")
            continue
        if kb_link is None:
            problems.append(f"  - 缺失底部链接 [{label}]：source line {source_link.line_no}")
            continue
        if source_link.value != kb_link.value:
            problems.append(
                f"  - 底部链接 [{label}] 内容不一致："
                f' source="{source_link.value}" kb="{kb_link.value}"'
            )

    has_issues = bool(problems)
    header = (
        f"{source_path.name}: FAIL"
        if has_issues
        else f"{source_path.name}: OK"
    )
    return [header, *problems], has_issues


def main() -> int:
    args = parse_args()
    doc_dir = args.doc_dir.resolve()
    references_path = (args.references or (doc_dir / "kb-references.md")).resolve()

    if not doc_dir.is_dir():
        print(f"error: doc_dir does not exist: {doc_dir}", file=sys.stderr)
        return 2
    if not references_path.is_file():
        print(f"error: references file does not exist: {references_path}", file=sys.stderr)
        return 2

    kb_sections = parse_kb_references(references_path)
    source_names = args.sources or default_source_names(doc_dir, kb_sections)
    if not source_names:
        print("error: no source markdown files found", file=sys.stderr)
        return 2

    source_paths = [doc_dir / name for name in source_names]
    missing_files = [path for path in source_paths if not path.is_file()]
    if missing_files:
        for path in missing_files:
            print(f"error: source file does not exist: {path}", file=sys.stderr)
        return 2

    issue_count = 0
    print(f"Checking {len(source_paths)} source document(s) against {references_path.name}")
    for source_path in source_paths:
        lines, has_issues = validate_doc(source_path, kb_sections.get(source_path.name), args.min_score)
        print("\n".join(lines))
        if has_issues:
            issue_count += 1

    extra_sections = sorted(
        name for name in kb_sections if name not in {path.name for path in source_paths}
    )
    if extra_sections:
        issue_count += len(extra_sections)
        print("kb-references.md contains sections without a matching source file:")
        for name in extra_sections:
            print(f"  - {name}")

    if issue_count:
        print(f"\nValidation failed: {issue_count} document(s) have citation issues.")
        return 1

    print("\nValidation passed: all citation contexts and link definitions matched.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
