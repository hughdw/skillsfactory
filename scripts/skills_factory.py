#!/usr/bin/env python3
"""Publish Skill packages and manage cross-repository symbolic links."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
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


@dataclass(frozen=True)
class LinkLocation:
    repo: Path
    directory: Path

    @property
    def path(self) -> Path:
        return self.repo / self.directory

    def record(self) -> dict[str, str]:
        return {"repo": str(self.repo), "directory": self.directory.as_posix()}


@dataclass
class LinkPlan:
    action: str
    location: LinkLocation
    # None means absent; strings are the exact readlink values.
    before: dict[str, str | None]
    after: dict[str, str | None]
    registry_before: bytes | None
    registry_after: bytes | None

    @property
    def changed(self) -> bool:
        return self.before != self.after or self.registry_before != self.registry_after


def display(value: object) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def normalize_repo_path(repo: str, *, resolve: bool = True) -> Path:
    if "\x00" in repo:
        raise SyncError("路径不能包含空字符")
    try:
        path = Path(repo).expanduser()
        return path.resolve() if resolve else Path(os.path.abspath(path))
    except (ValueError, RuntimeError) as error:
        raise SyncError(f"无效的仓库路径：{repo!r}：{error}") from error


def link_location(repo: str, directory: str, *, resolve_repo: bool = True) -> LinkLocation:
    if "\x00" in repo + directory:
        raise SyncError("路径不能包含空字符")
    relative = Path(directory)
    if relative.is_absolute() or relative == Path('.') or '..' in relative.parts:
        raise SyncError("--skills-dir 必须是仓库内部的非空相对目录，不接受 ..")
    return LinkLocation(normalize_repo_path(repo, resolve=resolve_repo), relative)


def check_link_location(root: Path, location: LinkLocation, *, require_repo: bool) -> bool:
    """Check each lexical component without following links below the repo root."""
    if location.path == root or root in location.path.parents:
        raise SyncError("链接位置不能位于 SkillsFactory 自身内部")
    info = path_stat(location.repo)
    if info is None:
        if require_repo:
            raise SyncError(f"目标仓库不存在：{location.repo}")
        return False
    require_directory(location.repo)
    if location.repo.resolve() != location.repo:
        raise SyncError(f"已登记仓库路径被软链接重定向：{location.repo}")
    current = location.repo
    for part in location.directory.parts:
        current /= part
        if path_stat(current) is None:
            return False
        require_directory(current)
    return True


def registry_path(root: Path) -> Path:
    return root / '.skills-factory' / 'registry.json'


def read_registry(root: Path) -> tuple[bytes | None, list[LinkLocation]]:
    path = registry_path(root)
    if path_stat(path.parent) is None:
        return None, []
    require_directory(path.parent)
    info = path_stat(path)
    if info is None:
        return None, []
    if not stat.S_ISREG(info.st_mode):
        raise SyncError(f"登记表必须是普通文件：{path}")
    raw = path.read_bytes()
    try:
        data = json.loads(raw)
        if not isinstance(data, dict) or set(data) != {'version', 'locations'}:
            raise ValueError('需要 version 和 locations')
        if type(data['version']) is not int or data['version'] != 1:
            raise ValueError('不支持的登记表版本')
        if not isinstance(data['locations'], list):
            raise ValueError('locations 必须是数组')
        locations = []
        for record in data['locations']:
            if not isinstance(record, dict) or set(record) != {'repo', 'directory'}:
                raise ValueError('无效的位置记录')
            repo, directory = record['repo'], record['directory']
            if not isinstance(repo, str) or not isinstance(directory, str):
                raise ValueError('位置字段必须为字符串')
            # Do not resolve registered paths: a moved/replaced repo is not a new owner.
            p, d = Path(repo), Path(directory)
            if (not p.is_absolute() or '..' in p.parts or str(p) != repo
                    or d.is_absolute() or d == Path('.') or '..' in d.parts
                    or d.as_posix() != directory or '\x00' in repo + directory):
                raise ValueError('登记路径必须是规范化绝对仓库路径和内部相对目录')
            location = LinkLocation(p, d)
            if location in locations:
                raise ValueError('重复的位置记录')
            locations.append(location)
        return raw, locations
    except (ValueError, UnicodeError) as error:
        raise SyncError(f"登记表损坏，不会覆盖 {path}：{error}") from error


def encode_registry(locations: list[LinkLocation]) -> bytes:
    records = [loc.record() for loc in sorted(locations, key=lambda loc: str(loc.path))]
    return (json.dumps({'version': 1, 'locations': records}, ensure_ascii=False, indent=2)
            + '\n').encode('utf-8')


def link_text(path: Path) -> str | None:
    info = path_stat(path)
    if info is None:
        return None
    if not stat.S_ISLNK(info.st_mode):
        raise SyncError(f"同名位置不是软链接，不覆盖或删除：{path}")
    return os.readlink(path)


def points_to_path(path: Path, text: str, expected: Path) -> bool:
    """Compare direct targets without resolving chained links."""
    # Accept normal absolute or canonical relative targets, not a path through
    # another symlink, nor a path whose intermediate '..' could hide one.
    target = Path(text)
    if target.is_absolute():
        return '..' not in target.parts and target == expected
    return target == Path(os.path.relpath(expected, path.parent))


def owns_link(root: Path, path: Path, text: str) -> bool:
    return points_to_path(path, text, root / 'skills' / path.name)


def link_status(root: Path, path: Path) -> tuple[str, str]:
    info = path.lstat()
    if not stat.S_ISLNK(info.st_mode):
        return '其它内容', '目录' if stat.S_ISDIR(info.st_mode) else '文件/特殊文件'
    text = os.readlink(path)
    if not owns_link(root, path, text):
        return '其它链接', text
    # Inspect the root before accessing a package beneath it; never follow a
    # replaced skills/ root to inspect an unrelated directory.
    root_info = path_stat(root / 'skills')
    if root_info is None:
        return '悬空链接', text
    if not stat.S_ISDIR(root_info.st_mode):
        return '源异常', text
    source_info = path_stat(root / 'skills' / path.name)
    if source_info is None:
        return '悬空链接', text
    if not stat.S_ISDIR(source_info.st_mode):
        return '源异常', text
    try:
        validate_link_source(root, path.name)
    except SyncError:
        return '源异常', text
    return '有效链接', text


def list_links(root: Path, repo: str | None, directory: str) -> None:
    _raw, registered = read_registry(root)
    locations = [link_location(repo, directory)] if repo is not None else registered
    if not locations:
        print('没有已登记链接位置。可使用 links list --repo <仓库> 检查指定位置。')
    for location in locations:
        print(f'\n链接位置 {display(location.path)}'
              + ('（已登记）' if location in registered else '（未登记）'))
        if not check_link_location(root, location, require_repo=False):
            print('  位置不存在')
            continue
        children = sorted(location.path.iterdir())
        if not children:
            print('  空目录')
        for path in children:
            status, detail = link_status(root, path)
            print(f'  {status} {display(path.name)} → {display(detail)}')


def source_names(root: Path) -> list[str]:
    require_directory(root / 'skills')
    names = []
    for path in sorted((root / 'skills').iterdir()):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise SyncError(f"Skill 不能是软链接：{path}")
        if stat.S_ISDIR(info.st_mode) and path_stat(path / 'SKILL.md') is not None:
            names.append(path.name)
    return names


def validate_link_source(root: Path, name: str) -> None:
    require_directory(root / 'skills')
    source = root / 'skills' / name
    entries = inventory(source)
    entry = entries.get(Path('SKILL.md'))
    if entry is None or entry.kind != 'file':
        raise SyncError(f"Skill 必须包含普通文件 SKILL.md：{source}")
    validate_metadata(source)


def build_link_plan(root: Path, action: str, location: LinkLocation,
                    names: list[str], all_skills: bool) -> LinkPlan:
    raw, locations = read_registry(root)
    if action == 'forget':
        # Missing or replaced locations are safe to forget: only edit the index.
        remaining = [loc for loc in locations if loc != location]
        after = encode_registry(remaining) if remaining != locations else raw
        return LinkPlan(action, location, {}, {}, raw, after)
    exists = check_link_location(root, location, require_repo=True)
    for name in names:
        validate_skill_name(name)
    if all_skills:
        if action == 'add':
            selected = source_names(root)
        else:
            selected = []
            if exists:
                for path in sorted(location.path.iterdir()):
                    info = path.lstat()
                    if stat.S_ISLNK(info.st_mode) and owns_link(root, path, os.readlink(path)):
                        selected.append(path.name)
    else:
        selected = list(dict.fromkeys(names))
    before, after = {}, {}
    for name in selected:
        validate_skill_name(name)
        if action == 'add':
            validate_link_source(root, name)
        path = location.path / name
        text = link_text(path) if exists else None
        if text is not None and not owns_link(root, path, text):
            raise SyncError(f"软链接不指向本库对应 Skill，不覆盖或删除：{path}")
        before[name] = text
        after[name] = (text if text is not None else str(root / 'skills' / name)) if action == 'add' else None
    if action == 'add' and selected and location not in locations:
        locations.append(location)
        registry_after = encode_registry(locations)
    else:
        registry_after = raw
    return LinkPlan(action, location, before, after, raw, registry_after)


def print_link_plan(plan: LinkPlan) -> None:
    print(f'链接位置 {display(plan.location.path)}')
    for name, old in plan.before.items():
        new = plan.after[name]
        action = '无变更' if new == old else ('创建软链接' if new is not None else '移除软链接')
        print(f'  {action} {display(plan.location.path / name)}'
              + (f' → {display(new)}' if new is not None else ''))
    if plan.registry_before != plan.registry_after:
        print('  ' + ('取消位置登记（不操作链接）' if plan.action == 'forget' else '登记链接位置'))
    if not plan.changed:
        print('无须变更。')


def write_registry(path: Path, data: bytes) -> None:
    """Atomic file replacement on the state directory's own filesystem."""
    fd, temporary = tempfile.mkstemp(prefix='.registry-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def create_link_directories(root: Path, location: LinkLocation, created: list[Path]) -> None:
    check_link_location(root, location, require_repo=True)
    current = location.repo
    for part in location.directory.parts:
        current /= part
        if path_stat(current) is None:
            current.mkdir()
            created.append(current)
        else:
            require_directory(current)


def apply_link_plan(root: Path, plan: LinkPlan) -> None:
    if not plan.changed:
        return
    # Re-plan immediately before writes; the preview is not an approved snapshot.
    current = build_link_plan(root, plan.action, plan.location, list(plan.before), False)
    if current != plan:
        raise SyncError('执行前链接或登记表状态发生变化，请重新运行')
    path = registry_path(root)
    old_mode = stat.S_IMODE(path.stat().st_mode) if plan.registry_before is not None else None
    transaction = Path(tempfile.mkdtemp(prefix='skills-factory-links-'))
    created: list[Path] = []
    touched: list[str] = []
    registry_touched = False
    preserve = False
    try:
        (transaction / 'recovery.json').write_text(json.dumps({
            'location': plan.location.record(), 'action': plan.action,
            'before': plan.before, 'after': plan.after, 'registry': str(path),
            'registry_existed': plan.registry_before is not None,
            'registry_mode': old_mode,
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        if plan.registry_before is not None:
            (transaction / 'registry.before.json').write_bytes(plan.registry_before)
        preserve = True
        try:
            if plan.action == 'add' and any(v is not None for v in plan.after.values()):
                create_link_directories(root, plan.location, created)
            for name, old in plan.before.items():
                new = plan.after[name]
                if new == old:
                    continue
                check_link_location(root, plan.location, require_repo=True)
                link = plan.location.path / name
                if link_text(link) != old:
                    raise SyncError(f'执行期间链接状态发生变化：{link}')
                if new is not None:
                    validate_link_source(root, name)
                touched.append(name)
                if new is None:
                    link.unlink()
                else:
                    link.symlink_to(new, target_is_directory=True)
            if plan.registry_before != plan.registry_after:
                current_raw, _ = read_registry(root)
                if current_raw != plan.registry_before:
                    raise SyncError('执行期间登记表发生变化')
                if path_stat(path.parent) is None:
                    path.parent.mkdir()
                    created.append(path.parent)
                require_directory(path.parent)
                registry_touched = True
                write_registry(path, plan.registry_after)
        except Exception as error:
            failures = []
            if registry_touched:
                try:
                    current_raw, _ = read_registry(root)
                    if current_raw != plan.registry_before:
                        if current_raw != plan.registry_after:
                            raise SyncError('登记表被其它操作修改，拒绝覆盖')
                        if plan.registry_before is None:
                            path.unlink()
                        else:
                            write_registry(path, plan.registry_before)
                            path.chmod(old_mode)
                except Exception as recovery_error:
                    failures.append(f'登记表 {path}：{recovery_error}')
            for name in reversed(touched):
                link = plan.location.path / name
                try:
                    check_link_location(root, plan.location, require_repo=True)
                    actual = link_text(link)
                    old, new = plan.before[name], plan.after[name]
                    if actual == old:
                        continue
                    if actual != new:
                        raise SyncError('链接被其它操作修改，拒绝覆盖')
                    if old is None:
                        link.unlink()
                    else:
                        link.symlink_to(old, target_is_directory=True)
                except Exception as recovery_error:
                    failures.append(f'{link}：{recovery_error}')
            for directory in reversed(created):
                try:
                    if directory != path.parent:
                        prefix = LinkLocation(plan.location.repo, directory.relative_to(plan.location.repo))
                        check_link_location(root, prefix, require_repo=True)
                    require_directory(directory)
                    directory.rmdir()  # Never recursively remove user contents.
                except Exception as recovery_error:
                    failures.append(f'本次新建目录 {directory}：{recovery_error}')
            if failures:
                raise ApplyError(f'写入失败：{error}\n恢复未完成：\n' + '\n'.join(failures)
                                 + f'\n保留恢复资料：{transaction}') from error
            preserve = False
            raise ApplyError(f'写入失败，已回滚本次链接和登记表变更：{error}') from error
        preserve = False
    except KeyboardInterrupt as error:
        if preserve:
            raise ApplyError(f'操作中断；请检查实际状态，保留恢复资料：{transaction}') from error
        raise ApplyError('准备中断，未修改链接或登记表。') from error
    finally:
        if not preserve:
            try:
                shutil.rmtree(transaction)
            except OSError as error:
                print(f'警告：恢复资料清理失败 {transaction}：{error}', file=sys.stderr)


SHARED_SKILLS_DIR = Path('.agents/skills')
CLAUDE_SKILLS_DIR = Path('.claude/skills')
AGENTS = ('claude-code', 'codex', 'antigravity')


def agent_links_repo(repo: str | None) -> Path:
    if repo is None:
        try:
            result = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True)
        except FileNotFoundError as error:
            raise SyncError('自动定位仓库需要 Git，请显式指定 --repo PATH') from error
        if result.returncode != 0 or not result.stdout:
            raise SyncError('无法从当前目录定位 Git 仓库根，请显式指定 --repo PATH')
        repo = os.fsdecode(result.stdout.removesuffix(b'\n'))
    root = normalize_repo_path(repo)
    require_directory(root)
    return root


def missing_agent_directories(repo: Path, relative: Path) -> list[Path]:
    """Check directory components from the repository root without following links."""
    missing = []
    path = repo
    for part in relative.parts:
        path /= part
        info = path_stat(path)
        if info is None:
            missing.append(path)
        elif not stat.S_ISDIR(info.st_mode):
            raise SyncError(f'目录冲突，需要实际目录：{display(path)}')
    return missing


def claude_link_state(repo: Path) -> tuple[list[Path], str | None]:
    missing = missing_agent_directories(repo, CLAUDE_SKILLS_DIR.parent)
    if missing:
        return missing, None
    path = repo / CLAUDE_SKILLS_DIR
    info = path_stat(path)
    if info is None:
        return missing, None
    if not stat.S_ISLNK(info.st_mode):
        raise SyncError(f'入口冲突，已有真实目录或文件：{display(path)}')
    target = os.readlink(path)
    if not points_to_path(path, target, repo / SHARED_SKILLS_DIR):
        raise SyncError(f'入口冲突，链接指向其它位置：{display(path)} → {display(target)}')
    return missing, target


def list_agent_links(repo: Path) -> None:
    shared = repo / SHARED_SKILLS_DIR
    print(f'目标仓库 {display(repo)}')
    try:
        shared_status = '缺失' if missing_agent_directories(repo, SHARED_SKILLS_DIR) else '有效目录'
    except SyncError as error:
        shared_status = str(error)
    print(f'共享技能目录 {display(shared)}：{shared_status}')

    try:
        _, target = claude_link_state(repo)
        if target is None:
            claude_status = '缺失'
        elif shared_status == '缺失':
            claude_status = '悬空链接'
        elif shared_status == '有效目录':
            claude_status = '有效链接'
        else:
            claude_status = '冲突，共享技能目录不可用'
        if target is not None:
            claude_status += f' → {display(target)}'
    except SyncError as error:
        claude_status = str(error)
    print(f'  claude-code {display(repo / CLAUDE_SKILLS_DIR)}：{claude_status}')
    for agent in AGENTS[1:]:
        print(f'  {agent} 直接读取共享技能目录：{shared_status}')


def plan_claude_link(repo: Path, operation: str) -> tuple[list[Path], str | None]:
    require_directory(repo)
    if repo.resolve() != repo:
        raise SyncError(f'仓库路径被软链接重定向：{display(repo)}')
    shared_missing = missing_agent_directories(repo, SHARED_SKILLS_DIR)
    claude_missing, target = claude_link_state(repo)
    return (shared_missing + claude_missing if operation == 'add' else []), target


def apply_claude_link(repo: Path, operation: str, directories: list[Path],
                      target: str | None) -> None:
    if plan_claude_link(repo, operation) != (directories, target):
        raise SyncError('执行前目录或链接状态发生变化，请重新运行')
    link = repo / CLAUDE_SKILLS_DIR
    if operation == 'remove':
        if target is not None:
            link.unlink()
        return

    created: list[tuple[Path, os.stat_result]] = []
    try:
        for directory in directories:
            if missing_agent_directories(repo, directory.parent.relative_to(repo)):
                raise SyncError(f'执行期间父目录已消失：{display(directory.parent)}')
            directory.mkdir()
            created.append((directory, directory.lstat()))
        if plan_claude_link(repo, operation) != ([], target):
            raise SyncError('执行期间目录或链接状态发生变化，请重新运行')
        if target is None:
            link.symlink_to(os.path.relpath(repo / SHARED_SKILLS_DIR, link.parent),
                            target_is_directory=True)
    except (OSError, SyncError, KeyboardInterrupt) as error:
        failures = []
        for directory, original in reversed(created):
            try:
                require_directory(repo)
                if repo.resolve() != repo or missing_agent_directories(repo, directory.relative_to(repo)):
                    raise SyncError('目录路径已发生变化')
                if not os.path.samestat(original, directory.lstat()):
                    raise SyncError('目录已被替换')
                directory.rmdir()
            except (OSError, SyncError) as recovery_error:
                failures.append(f'{display(directory)}：{recovery_error}')
        message = f'创建失败：{error or "操作中断"}'
        if failures:
            message += '\n恢复未完成，以下目录未能清理：\n' + '\n'.join(failures)
        raise ApplyError(message) from error


def run_agent_links(args: argparse.Namespace) -> None:
    repo = agent_links_repo(args.repo)
    if args.operation == 'list':
        list_agent_links(repo)
        return
    if args.agent != 'claude-code':
        if args.operation == 'add':
            print(f'{args.agent} 直接读取 .agents/skills。可使用 links add 向共享技能目录添加 Skill。')
        else:
            print(f'{args.agent} 仍会直接读取 .agents/skills。此命令无法单独关闭其技能发现。')
        return

    directories, target = plan_claude_link(repo, args.operation)
    link = repo / CLAUDE_SKILLS_DIR
    print(f'目标仓库 {display(repo)}')
    for directory in directories:
        print(f'  创建目录 {display(directory)}')
    if args.operation == 'add' and target is None:
        relative = os.path.relpath(repo / SHARED_SKILLS_DIR, link.parent)
        print(f'  创建软链接 {display(link)} → {display(relative)}')
    elif args.operation == 'remove' and target is not None:
        print(f'  移除软链接 {display(link)}')
    elif directories:
        print(f'  保留现有软链接 {display(link)} → {display(target)}')
    else:
        print('无须变更。')
        return
    if args.apply:
        apply_claude_link(repo, args.operation, directories, target)
        print('执行完成。')
    else:
        print('仅预览，未写入。确认后添加 --apply 重新运行。')


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SkillsFactory：发布同步、Skill 软链接和 Agent 技能目录链接管理。")
    commands = parser.add_subparsers(dest="command", required=True)
    sync = commands.add_parser("sync", help="workbench 发布包 → skills（默认只预览）")
    sync.add_argument("names", nargs="*", metavar="技能名", help="一个或多个发布包目录名")
    sync.add_argument("--all", action="store_true", dest="all_skills", help="选择全部标准发布包")
    sync.add_argument("--apply", action="store_true", help="明确授权执行本次同步；不传则只预览")
    links = commands.add_parser("links", help="管理指向 skills/ 的软链接")
    operations = links.add_subparsers(dest="operation", required=True)
    for operation, help_text in (("list", "展示实际链接状态"), ("add", "创建软链接"),
                                 ("remove", "移除本库软链接"), ("forget", "仅取消位置登记")):
        sub = operations.add_parser(operation, help=help_text)
        sub.add_argument("--repo", required=operation != "list", help="使用方仓库根路径")
        sub.add_argument("--skills-dir", default=None, help="仓库内部相对目录，默认 .agents/skills")
        if operation in {"add", "remove"}:
            sub.add_argument("names", nargs="*", metavar="技能名")
            sub.add_argument("--all", action="store_true", dest="all_skills")
        if operation != "list":
            sub.add_argument("--apply", action="store_true", help="明确授权写入；默认只预览")
    agent_links = commands.add_parser('agent-links', help='管理仓库内的 Agent 技能目录链接')
    agent_operations = agent_links.add_subparsers(dest='operation', required=True)
    for operation, help_text in (('list', '展示 Agent 技能目录状态'),
                                 ('add', '接入共享技能目录'), ('remove', '解除目录链接')):
        sub = agent_operations.add_parser(operation, help=help_text)
        sub.add_argument('--repo', help='目标仓库根路径，默认从当前目录定位 Git 仓库根')
        if operation != 'list':
            sub.add_argument('agent', choices=AGENTS)
            sub.add_argument('--apply', action='store_true', help='明确授权写入；默认只预览')
    args = parser.parse_args(argv)
    if args.command == 'agent-links':
        return args
    if args.command == "links":
        if args.operation == "list" and args.skills_dir is not None and args.repo is None:
            parser.error("--skills-dir 必须同时指定 --repo")
        if args.skills_dir is None:
            args.skills_dir = ".agents/skills"
        if args.operation not in {"add", "remove"}:
            return args
    if bool(args.names) == args.all_skills:
        parser.error("必须指定一个或多个技能名，或单独使用 --all；两者互斥")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(__file__).resolve().parent.parent
    try:
        if args.command == 'agent-links':
            run_agent_links(args)
            return 0
        if args.command == "links":
            if args.operation == "list":
                list_links(root, args.repo, args.skills_dir)
                return 0
            if args.operation == "forget":
                # Do not resolve a registered path that may now be a symlink,
                # including a dangling or cyclic one. Forget only edits the index.
                lexical = link_location(args.repo, args.skills_dir, resolve_repo=False)
                location = (lexical if lexical in read_registry(root)[1]
                            else link_location(args.repo, args.skills_dir))
            else:
                location = link_location(args.repo, args.skills_dir)
            plan = build_link_plan(root, args.operation, location,
                                   getattr(args, "names", []), getattr(args, "all_skills", False))
            print_link_plan(plan)
            if args.apply:
                apply_link_plan(root, plan)
                print("执行完成。" if plan.changed else "无须写入。")
            else:
                print("仅预览，未写入。确认后添加 --apply 重新运行。")
            return 0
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
        label = "同步失败" if args.command == "sync" else "链接操作失败"
        print(f"{label}：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
