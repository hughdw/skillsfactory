#!/usr/bin/env python3
"""Preview or explicitly apply workbench release packages to skills/."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
from dataclasses import dataclass


class SyncError(Exception):
    """Invalid input or an unsafe filesystem layout (exit 2)."""


class ApplyError(Exception):
    """A failed write, possibly with recovery information (exit 1)."""


@dataclass(frozen=True)
class Entry:
    kind: str
    mode: int
    digest: str = ""


@dataclass(frozen=True)
class Change:
    action: str
    path: Path
    detail: str = ""


@dataclass
class Plan:
    name: str
    source: Path
    target: Path
    before: dict[Path, Entry]
    after: dict[Path, Entry]
    changes: list[Change]


def path_stat(path: Path) -> os.stat_result | None:
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def require_directory(path: Path) -> None:
    info = path_stat(path)
    if info is None or not stat.S_ISDIR(info.st_mode):
        raise SyncError(f"需要实际目录，不接受软链接：{path}")


def ignored(name: str) -> bool:
    return name in {".git", ".DS_Store", "__pycache__"} or name.endswith(
        (".pyc", ".pyo")
    )


def inventory(root: Path, *, filtered: bool = False) -> dict[Path, Entry]:
    """Inspect links before filtering; never follow them, even in ignored trees."""
    entries: dict[Path, Entry] = {}

    def visit(path: Path, excluded: bool = False) -> None:
        info = path.lstat()
        if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
            raise SyncError(f"拒绝软链接或特殊文件：{path}")
        relative = path.relative_to(root)
        excluded = excluded or (filtered and relative != Path(".") and ignored(path.name))
        if not excluded:
            digest = ""
            if stat.S_ISREG(info.st_mode):
                with path.open("rb") as stream:
                    hasher = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        hasher.update(chunk)
                    digest = hasher.hexdigest()
            entries[relative] = Entry(
                "dir" if stat.S_ISDIR(info.st_mode) else "file",
                stat.S_IMODE(info.st_mode),
                digest,
            )
        if stat.S_ISDIR(info.st_mode):
            for child in sorted(path.iterdir()):
                visit(child, excluded)

    require_directory(root)
    visit(root)
    return entries


def validate_skill_name(name: str) -> None:
    if not name or name in {".", ".."} or "/" in name or "\\" in name or "\x00" in name:
        raise SyncError(f"技能名必须是单个目录名：{name!r}")


def discover(root: Path) -> dict[str, Path]:
    """Only inspect the documented two-level release-package layout."""
    require_directory(root / "workbench")
    require_directory(root / "skills")
    sources: dict[str, Path] = {}
    for workspace in sorted((root / "workbench").iterdir()):
        if workspace.name == "_template":
            continue
        # Non-workspace historical files are not candidates. Symlinks that could
        # redirect discovery must be rejected rather than silently followed.
        info = workspace.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise SyncError(f"工作区不能是软链接：{workspace}")
        if not stat.S_ISDIR(info.st_mode):
            continue
        drafts = workspace / "drafts"
        if path_stat(drafts) is None:
            continue
        require_directory(drafts)
        for package in sorted(drafts.iterdir()):
            info = package.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise SyncError(f"发布包不能是软链接：{package}")
            if not stat.S_ISDIR(info.st_mode):
                continue
            if path_stat(package / "SKILL.md") is None:
                continue
            validate_skill_name(package.name)
            if package.name in sources:
                raise SyncError(
                    f"技能名冲突 {package.name!r}：{sources[package.name]} 和 {package}"
                )
            sources[package.name] = package
    return sources


def scalar(value: str, location: Path) -> str:
    """Read string scalars, not an entire YAML document or arbitrary tags."""
    value = value.strip()
    if value.startswith('"'):
        try:
            result, end = json.JSONDecoder().raw_decode(value)
        except ValueError as error:
            raise SyncError(f"不支持的双引号字符串：{location}") from error
        tail = value[end:].strip()
        if not isinstance(result, str) or (tail and not tail.startswith("#")):
            raise SyncError(f"元数据必须是字符串：{location}")
        return result
    if value.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)'\s*(?:#.*)?", value)
        if not match:
            raise SyncError(f"无效的单引号字符串：{location}")
        return match.group(1).replace("''", "'")
    value = re.split(r"\s+#", value, maxsplit=1)[0].rstrip()
    if (
        not value
        or value.startswith(("#", "[", "{", "&", "*", "!", "|", ">", "@", "`"))
        or value.lower() in {"null", "~", "true", "false", ".nan", ".inf", "+.inf", "-.inf"}
        or re.fullmatch(
            r"[-+]?(?:(?:[0-9][0-9_]*)(?:\.[0-9_]*)?|\.[0-9_]+)(?:[eE][-+]?[0-9]+)?"
            r"|[-+]?0[xX][0-9a-fA-F_]+|[-+]?0[oO][0-7_]+|[-+]?0[bB][01_]+",
            value,
        )
    ):
        raise SyncError(f"元数据必须是非空字符串：{location}")
    return value


def validate_metadata(package: Path) -> None:
    location = package / "SKILL.md"
    try:
        lines = location.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeError as error:
        raise SyncError(f"SKILL.md 必须是 UTF-8：{location}") from error
    if not lines or lines[0] != "---":
        raise SyncError(f"SKILL.md 缺少顶部 frontmatter：{location}")
    end = next((i for i in range(1, len(lines)) if lines[i] == "---"), None)
    if end is None:
        raise SyncError(f"frontmatter 未结束：{location}")
    fields: dict[str, str] = {}
    for index in range(1, end):
        match = re.fullmatch(r"(name|description):[ \t]*(.*)", lines[index])
        if not match:
            continue
        key, raw = match.groups()
        raw = raw.strip()
        if key in fields:
            raise SyncError(f"重复的 {key}：{location}")
        if re.fullmatch(r"[|>](?:[+-]?[1-9]?|[1-9][+-]?)(?:\s+#.*)?", raw):
            block = []
            for line in lines[index + 1 : end]:
                if line and not line[0].isspace():
                    break
                block.append(line.strip())
            value = "\n".join(block).strip()
        else:
            value = scalar(raw, location)
        if not value.strip():
            raise SyncError(f"{key} 不能为空：{location}")
        fields[key] = value
    if fields.get("name") != package.name:
        raise SyncError(f"name 必须与发布包目录名 {package.name!r} 一致：{location}")
    if not fields.get("description", "").strip():
        raise SyncError(f"缺少非空 description：{location}")


def make_changes(before: dict[Path, Entry], after: dict[Path, Entry]) -> list[Change]:
    changes = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old == new:
            continue
        if new is None:
            changes.append(Change("删除", path, old.kind))
        elif old is None:
            changes.append(Change("新增", path, new.kind))
        else:
            detail = f"{old.kind} → {new.kind}" if old.kind != new.kind else "内容/权限"
            changes.append(Change("修改", path, detail))
    return changes


def build_plans(root: Path, names: list[str], all_skills: bool) -> list[Plan]:
    for name in names:
        validate_skill_name(name)
    sources = discover(root)
    selected = sorted(sources) if all_skills else list(dict.fromkeys(names))
    missing = [name for name in selected if name not in sources]
    if missing:
        raise SyncError(f"找不到标准发布包：{', '.join(missing)}")
    plans = []
    for name in selected:
        source, target = sources[name], root / "skills" / name
        after = inventory(source, filtered=True)
        skill_file = after.get(Path("SKILL.md"))
        if skill_file is None or skill_file.kind != "file":
            raise SyncError(f"SKILL.md 必须是普通文件：{source}")
        validate_metadata(source)
        before = inventory(target) if path_stat(target) is not None else {}
        plans.append(Plan(name, source, target, before, after, make_changes(before, after)))
    return plans


def print_plans(plans: list[Plan]) -> None:
    if not plans:
        print("未发现标准发布包；无变更。")
        return
    for plan in plans:
        print(f"\n[{plan.name}]")
        if not plan.changes:
            print("  无变更")
        for change in plan.changes:
            suffix = f"（{change.detail}）" if change.detail else ""
            # JSON escaping keeps filenames containing newlines/control chars on
            # one terminal line without changing the actual filesystem path.
            display = json.dumps(
                (Path("skills") / plan.name / change.path).as_posix(), ensure_ascii=False
            )
            print(f"  {change.action} {display}{suffix}")
    counts = {action: 0 for action in ("新增", "修改", "删除")}
    for plan in plans:
        for change in plan.changes:
            counts[change.action] += 1
    print("\n计划：" + "，".join(f"{action} {count}" for action, count in counts.items()))


def copy_snapshot(source: Path, destination: Path, entries: dict[Path, Entry]) -> None:
    """Copy validated regular entries; filtering has already defined the set."""
    destination.mkdir()
    for relative, entry in sorted(entries.items(), key=lambda item: len(item[0].parts)):
        if relative == Path("."):
            continue
        target = destination / relative
        if entry.kind == "dir":
            target.mkdir()
        else:
            shutil.copy2(source / relative, target)
    # Set directory permissions last so read-only source dirs remain copyable.
    for relative, entry in sorted(
        entries.items(), key=lambda item: len(item[0].parts), reverse=True
    ):
        if entry.kind == "dir":
            (destination / relative).chmod(entry.mode)


def make_directories_writable(root: Path) -> None:
    """Temporarily allow updates/cleanup of validated read-only directories."""
    for current, directories, _files in os.walk(root, followlinks=False):
        path = Path(current)
        if path.is_symlink():
            raise SyncError(f"目录变成了软链接：{path}")
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode & 0o700 != 0o700:
            path.chmod(mode | 0o700)
        # os.walk does not descend into symlink directories with followlinks=False.
        for name in directories:
            if (path / name).is_symlink():
                raise SyncError(f"目录变成了软链接：{path / name}")


def remove_path(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        make_directories_writable(path)
        shutil.rmtree(path)
    else:
        path.unlink()


def apply_one(plan: Plan, staged: Path) -> None:
    """Mutate only changed entries, leaving unchanged files and inodes alone."""
    make_directories_writable(staged)
    if plan.before:
        make_directories_writable(plan.target)
    removed = [
        path for path, old in plan.before.items()
        if path not in plan.after or old.kind != plan.after[path].kind
    ]
    # Remove deepest entries first to support directory/file replacements.
    for relative in sorted(removed, key=lambda path: len(path.parts), reverse=True):
        path = plan.target / relative
        if plan.before[relative].kind == "dir":
            path.rmdir()
        else:
            path.unlink()
    for relative, entry in sorted(plan.after.items(), key=lambda item: len(item[0].parts)):
        target = plan.target / relative
        old = plan.before.get(relative)
        if entry.kind == "dir":
            if old is None or old.kind != "dir":
                target.mkdir()
        elif old != entry:
            # Atomic replacement avoids exposing partially copied file contents.
            temporary = staged / relative
            os.replace(temporary, target)
    for relative, entry in sorted(
        plan.after.items(), key=lambda item: len(item[0].parts), reverse=True
    ):
        if entry.kind == "dir":
            (plan.target / relative).chmod(entry.mode)


def restore_one(plan: Plan, backup: Path) -> None:
    if path_stat(plan.target) is not None:
        remove_path(plan.target)
    if plan.before:
        # Moving a directory to a new parent can require write permission on
        # the directory itself (notably on macOS, to update its '..' entry).
        original_mode = plan.before[Path(".")].mode
        backup.chmod(original_mode | 0o700)
        try:
            os.replace(backup, plan.target)
        except OSError:
            backup.chmod(original_mode)
            raise
        plan.target.chmod(original_mode)


def apply_plans(root: Path, plans: list[Plan]) -> None:
    changed = [plan for plan in plans if plan.changes]
    if not changed:
        return
    transaction = Path(tempfile.mkdtemp(prefix=".skills-factory-sync-", dir=root))
    touched: list[tuple[Plan, Path]] = []
    preserve = False
    try:
        # No delivery writes until every stage and every backup is ready.
        for index, plan in enumerate(changed):
            copy_snapshot(plan.source, transaction / f"stage-{index}", plan.after)
            if inventory(transaction / f"stage-{index}") != plan.after:
                raise SyncError(f"准备期间发布包发生变化：{plan.source}")
            if plan.before:
                copy_snapshot(plan.target, transaction / f"backup-{index}", plan.before)
                if inventory(transaction / f"backup-{index}") != plan.before:
                    raise SyncError(f"准备期间目标发生变化：{plan.target}")
        # Catch common accidental concurrent changes before the first write.
        for plan in changed:
            current = inventory(plan.target) if path_stat(plan.target) is not None else {}
            if current != plan.before:
                raise SyncError(f"执行前目标发生变化：{plan.target}")
        preserve = True  # Never discard recovery data during an interrupted write.
        try:
            for index, plan in enumerate(changed):
                backup = transaction / f"backup-{index}"
                touched.append((plan, backup))
                apply_one(plan, transaction / f"stage-{index}")
        except Exception as error:
            failures = []
            for plan, backup in reversed(touched):
                try:
                    restore_one(plan, backup)
                except Exception as recovery_error:
                    recovery = f"备份：{backup}" if plan.before else "原目标不存在，需恢复为不存在"
                    failures.append(f"{plan.target}：{recovery_error}；{recovery}")
            if failures:
                preserve = True
                raise ApplyError(
                    f"写入失败：{error}\n恢复未完成：\n" + "\n".join(failures)
                    + f"\n保留恢复资料：{transaction}"
                ) from error
            preserve = False
            raise ApplyError(f"写入失败，已回滚本次全部已触及目标：{error}") from error
        preserve = False
    except KeyboardInterrupt as error:
        message = f"操作中断；保留恢复资料：{transaction}" if preserve else "准备中断，交付目录未写入"
        raise ApplyError(message) from error
    finally:
        if not preserve:
            try:
                remove_path(transaction)
            except OSError as error:
                print(f"警告：临时资料清理失败，请检查 {transaction}：{error}", file=sys.stderr)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SkillsFactory：预览或显式同步权威发布包。")
    commands = parser.add_subparsers(dest="command", required=True)
    sync = commands.add_parser("sync", help="workbench 发布包 → skills（默认只预览）")
    sync.add_argument("names", nargs="*", metavar="技能名", help="一个或多个发布包目录名")
    sync.add_argument("--all", action="store_true", dest="all_skills", help="选择全部标准发布包")
    sync.add_argument("--apply", action="store_true", help="明确授权执行本次同步；不传则只预览")
    args = parser.parse_args(argv)
    if bool(args.names) == args.all_skills:
        parser.error("必须指定一个或多个技能名，或单独使用 --all；两者互斥")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(__file__).resolve().parent.parent
    try:
        plans = build_plans(root, args.names, args.all_skills)
        print_plans(plans)
        if args.apply:
            apply_plans(root, plans)
            print("执行完成。" if any(plan.changes for plan in plans) else "无须写入。")
        else:
            print("仅预览，未写入。确认后添加 --apply 重新运行。")
    except SyncError as error:
        print(f"校验失败：{error}", file=sys.stderr)
        return 2
    except (OSError, ApplyError) as error:
        print(f"同步失败：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
