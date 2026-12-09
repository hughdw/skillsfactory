#!/usr/bin/env python3
"""Create an isolated skill workbench from this repository's template."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
PLACEHOLDER = "<skill-name>"
REQUIRED_FILES = ("AGENTS.md", "BRIEF.md")
REQUIRED_DIRECTORIES = ("drafts", "fixtures", "notes", "references")


class PreparationError(Exception):
    """A user-correctable preparation failure."""


def validate_name(name: str) -> None:
    if len(name) >= 64:
        raise PreparationError("skill name must be fewer than 64 characters")
    if not NAME_PATTERN.fullmatch(name):
        raise PreparationError(
            "skill name must contain only lowercase letters, digits, and single "
            "hyphen-separated segments"
        )


def validate_repository(root: Path) -> None:
    required_files = (root / "README.md", root / "workbench" / "README.md")
    required_directories = (root / "skills", root / "workbench")

    for path in required_files:
        if not path.is_file():
            raise PreparationError(f"repository marker does not exist: {path}")
    for path in required_directories:
        if not path.is_dir():
            raise PreparationError(f"repository directory does not exist: {path}")


def validate_template(template: Path) -> dict[str, str]:
    if not template.is_dir():
        raise PreparationError(f"template directory does not exist: {template}")

    source_text: dict[str, str] = {}
    for filename in REQUIRED_FILES:
        path = template / filename
        if not path.is_file():
            raise PreparationError(f"template file does not exist: {path}")
        text = path.read_text(encoding="utf-8")
        if PLACEHOLDER not in text:
            raise PreparationError(f"template placeholder missing from: {path}")
        source_text[filename] = text

    for dirname in REQUIRED_DIRECTORIES:
        path = template / dirname
        if not path.is_dir():
            raise PreparationError(f"template directory does not exist: {path}")

    return source_text


def prepare_workbench(repo_root: Path, name: str) -> Path:
    validate_name(name)

    root = repo_root.expanduser().resolve()
    validate_repository(root)
    workbench = root / "workbench"
    template = Path(__file__).resolve().parents[1] / "assets" / "workbench-template"
    destination = workbench / name
    source_text = validate_template(template)

    if destination.exists():
        raise PreparationError(f"destination already exists: {destination}")

    destination_created = False
    try:
        destination.mkdir()
        destination_created = True
        shutil.copytree(template, destination, dirs_exist_ok=True)
        for filename, text in source_text.items():
            (destination / filename).write_text(
                text.replace(PLACEHOLDER, name), encoding="utf-8"
            )
    except Exception:
        if destination_created and destination.exists():
            shutil.rmtree(destination)
        raise

    return destination


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare an isolated skill workbench from the bundled template."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        type=Path,
        help="SkillsFactory repository root",
    )
    parser.add_argument("--name", required=True, help="new skill name")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        destination = prepare_workbench(args.repo_root, args.name)
    except PreparationError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"error: unable to prepare workbench: {error}", file=sys.stderr)
        return 1

    print(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
