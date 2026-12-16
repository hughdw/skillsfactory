"""Cross-repository links; every write is confined to temporary fixtures."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'skills_factory.py'
SPEC = importlib.util.spec_from_file_location('skills_factory_links_test', SCRIPT)
cli = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = cli
SPEC.loader.exec_module(cli)


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / 'factory'
        (self.root / 'scripts').mkdir(parents=True)
        (self.root / 'skills').mkdir()
        shutil.copy2(SCRIPT, self.root / 'scripts' / SCRIPT.name)
        self.repo = self.base / 'consumer with spaces'
        self.repo.mkdir()
        self.location = cli.link_location(str(self.repo), '.agents/skills')
        self.directory = self.location.path
        self.registry = cli.registry_path(self.root)
        self.skill('alpha')
        self.skill('beta')

    def skill(self, name):
        path = self.root / 'skills' / name
        path.mkdir()
        (path / 'SKILL.md').write_text(
            f'---\nname: {json.dumps(name)}\ndescription: Test skill\n---\n# Test\n', encoding='utf-8')
        return path

    def run_cli(self, operation, *args, expected=0, repo=True):
        command = [sys.executable, str(self.root / 'scripts' / SCRIPT.name), 'links', operation]
        if repo:
            command += ['--repo', str(self.repo)]
        result = subprocess.run(command + list(args), cwd=self.base, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def plan(self, action='add', names=('alpha', 'beta'), all_skills=False):
        return cli.build_link_plan(self.root, action, self.location, list(names), all_skills)

    def add(self, *names):
        cli.apply_link_plan(self.root, self.plan(names=names or ('alpha',)))

    def make_link(self, name='alpha', target=None):
        self.directory.mkdir(parents=True, exist_ok=True)
        link = self.directory / name
        link.symlink_to(target or self.root / 'skills' / name, target_is_directory=True)
        return link

    def snapshot(self):
        result = {}
        for path in self.base.rglob('*'):
            info = path.lstat()
            if path.is_symlink():
                value = ('link', os.readlink(path))
            elif path.is_file():
                value = ('file', path.read_bytes(), info.st_mtime_ns, info.st_ino)
            else:
                value = ('dir',)
            result[str(path.relative_to(self.base))] = value
        return result

    def test_add_preview_and_list_are_read_only(self):
        before = self.snapshot()
        self.assertIn('创建软链接', self.run_cli('add', 'alpha', 'beta').stdout)
        self.assertIn('位置不存在', self.run_cli('list').stdout)
        self.assertIn('位置不存在', self.run_cli('list', repo=False).stdout)
        self.assertEqual(self.snapshot(), before)

    def test_factory_default_add_uses_relative_target_without_registration(self):
        self.repo = self.root
        result = self.run_cli('add', 'alpha', '--apply')
        link = self.root / '.agents' / 'skills' / 'alpha'
        self.assertIn('创建软链接', result.stdout)
        self.assertEqual(os.readlink(link), '../../skills/alpha')
        self.assertFalse(self.registry.exists())
        self.assertIn('有效链接', self.run_cli('list', repo=False).stdout)
        moved = self.base / 'moved factory'
        self.root.rename(moved)
        self.assertTrue((moved / '.agents/skills/alpha/SKILL.md').is_file())

    def test_batch_add_absolute_targets_and_registry(self):
        self.run_cli('add', 'alpha', 'beta', 'alpha', '--apply')
        for name in ('alpha', 'beta'):
            self.assertEqual(os.readlink(self.directory / name), str(self.root / 'skills' / name))
        self.assertEqual(cli.read_registry(self.root)[1], [self.location])
        self.assertIn('有效链接', self.run_cli('list', repo=False).stdout)
        self.assertEqual((self.directory / 'alpha' / 'SKILL.md').read_bytes(),
                         (self.root / 'skills' / 'alpha' / 'SKILL.md').read_bytes())

    def test_idempotent_add_does_not_rewrite_registry_or_links(self):
        self.add('alpha')
        before = self.snapshot()
        self.run_cli('add', 'alpha', '--apply')
        self.assertEqual(self.snapshot(), before)

    def test_manual_links_are_visible_and_registered_without_replacement(self):
        link = self.make_link()
        inode = link.lstat().st_ino
        self.assertIn('有效链接', self.run_cli('list').stdout)
        self.assertFalse(self.registry.exists())
        self.run_cli('add', 'alpha', '--apply')
        self.assertEqual(link.lstat().st_ino, inode)
        self.assertTrue(self.registry.exists())

    def test_canonical_relative_manual_link_is_recognized(self):
        relative = os.path.relpath(self.root / 'skills' / 'alpha', self.directory)
        link = self.make_link(target=relative)
        self.run_cli('add', 'alpha', '--apply')
        self.assertEqual(os.readlink(link), relative)
        self.run_cli('remove', 'alpha', '--apply')
        self.assertFalse(link.is_symlink())

    def test_direct_links_with_dot_or_trailing_slash_are_recognized(self):
        for text in (str(self.root / 'skills' / 'alpha') + '/',
                     str(self.root / 'skills') + '/./alpha',
                     './' + os.path.relpath(self.root / 'skills' / 'alpha', self.directory)):
            with self.subTest(text=text):
                link = self.make_link(target=text)
                self.run_cli('add', 'alpha', '--apply')
                self.assertEqual(os.readlink(link), text)
                self.run_cli('remove', 'alpha', '--apply')
                self.assertFalse(link.is_symlink())

    def test_sync_update_is_visible_through_cli_created_link(self):
        self.add()
        link = self.directory / 'alpha'
        inode = link.lstat().st_ino
        registry = self.registry.read_bytes()
        package = self.root / 'workbench' / 'alpha' / 'drafts' / 'alpha'
        package.mkdir(parents=True)
        (package / 'SKILL.md').write_bytes((self.root / 'skills' / 'alpha' / 'SKILL.md').read_bytes())
        (package / 'new-resource.txt').write_text('updated through sync')
        result = subprocess.run([sys.executable, str(self.root / 'scripts' / SCRIPT.name),
                                 'sync', 'alpha', '--apply'], cwd=self.base,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((link / 'new-resource.txt').read_text(), 'updated through sync')
        self.assertEqual(link.lstat().st_ino, inode)
        self.assertEqual(self.registry.read_bytes(), registry)

    def test_add_under_workbench_drafts_does_not_block_sync(self):
        self.repo = self.root
        drafts = self.root / 'workbench' / 'workspace' / 'drafts'
        package = drafts / 'beta'
        package.mkdir(parents=True)
        (package / 'SKILL.md').write_bytes((self.root / 'skills/beta/SKILL.md').read_bytes())
        (package / 'new-resource.txt').write_text('updated through sync')
        directories = [self.root / 'workbench', drafts, package / 'resources']
        if (self.root / 'WORKBENCH').exists():
            directories.append(self.root / 'WORKBENCH/workspace/DRAFTS')
        for directory in directories:
            with self.subTest(directory=directory):
                before = self.snapshot()
                result = self.run_cli('add', 'alpha', '--skills-dir',
                                      str(directory.relative_to(self.root)), '--apply', expected=2)
                self.assertIn('sync 扫描', result.stderr)
                self.assertEqual(self.snapshot(), before)
        self.repo = self.base
        factory_names = [self.root.name]
        if self.root.with_name(self.root.name.upper()).exists():
            factory_names.append(self.root.name.upper())
        for factory_name in factory_names:
            with self.subTest(factory_name=factory_name):
                before = self.snapshot()
                self.run_cli('add', 'alpha', '--skills-dir',
                             f'{factory_name}/workbench/workspace/drafts', '--apply', expected=2)
                self.assertEqual(self.snapshot(), before)
        self.repo = self.root
        legacy_link = drafts / 'alpha'
        legacy_link.symlink_to('../../../skills/alpha')
        self.run_cli('remove', 'alpha', '--skills-dir', 'workbench/workspace/drafts', '--apply')
        self.assertFalse(legacy_link.is_symlink())
        result = subprocess.run([sys.executable, str(self.root / 'scripts' / SCRIPT.name),
                                 'sync', 'beta', '--apply'], cwd=self.base,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.root / 'skills/beta/new-resource.txt').read_text(), 'updated through sync')

    def test_add_allows_locations_outside_workbench_release_paths(self):
        self.run_cli('add', 'alpha', '--skills-dir', 'workbench/workspace/drafts', '--apply')
        self.repo = self.root
        directories = ['workbench/workspace/notes', 'workbench/_template/drafts']
        if not (self.root / 'SKILLS').exists():
            directories.append('workbench/workspace/DRAFTS')
        for directory in directories:
            with self.subTest(directory=directory):
                self.run_cli('add', 'alpha', '--skills-dir', directory, '--apply')
                self.assertTrue((self.root / directory / 'alpha/SKILL.md').is_file())

    def test_all_is_snapshot_not_subscription_and_ignores_non_skill_files(self):
        (self.root / 'skills' / '.DS_Store').write_text('ignored')
        (self.root / 'skills' / 'not-a-skill').mkdir()
        self.run_cli('add', '--all', '--apply')
        self.skill('gamma')
        self.assertEqual(sorted(p.name for p in self.directory.iterdir()), ['alpha', 'beta'])

    def test_empty_all_does_not_create_state_or_target(self):
        shutil.rmtree(self.root / 'skills')
        (self.root / 'skills').mkdir()
        self.run_cli('add', '--all', '--apply')
        self.assertFalse(self.directory.exists())
        self.assertFalse(self.registry.parent.exists())

    def test_sync_workbench_is_not_required(self):
        self.assertFalse((self.root / 'workbench').exists())
        self.run_cli('add', 'alpha', '--apply')

    def test_invalid_selected_skill_blocks_entire_batch(self):
        (self.root / 'skills' / 'beta' / 'SKILL.md').write_text('invalid')
        before = self.snapshot()
        self.run_cli('add', 'alpha', 'beta', '--apply', expected=2)
        self.assertEqual(self.snapshot(), before)

    def test_invalid_candidate_blocks_all(self):
        (self.root / 'skills' / 'beta' / 'SKILL.md').write_text('invalid')
        self.run_cli('add', '--all', '--apply', expected=2)
        self.assertFalse(self.directory.exists())

    def test_unselected_invalid_skill_does_not_block_named_add(self):
        (self.root / 'skills' / 'beta' / 'SKILL.md').write_text('invalid')
        self.run_cli('add', 'alpha', '--apply')

    def test_missing_source_blocks_all_writes(self):
        before = self.snapshot()
        self.run_cli('add', 'alpha', 'missing', '--apply', expected=2)
        self.assertEqual(self.snapshot(), before)

    def test_source_links_and_special_files_are_rejected(self):
        external = self.base / 'external'
        external.write_text('untouched')
        for filename in ('resource', 'SKILL.md'):
            with self.subTest(filename=filename):
                path = self.root / 'skills' / 'alpha' / filename
                original = path.read_bytes() if path.exists() else None
                if path.exists():
                    path.unlink()
                path.symlink_to(external)
                self.run_cli('add', 'alpha', '--apply', expected=2)
                path.unlink()
                if original is not None:
                    path.write_bytes(original)
        fifo = self.root / 'skills' / 'alpha' / 'pipe'
        os.mkfifo(fifo)
        self.run_cli('add', 'alpha', '--apply', expected=2)
        self.assertFalse(self.directory.exists())

    def test_symlink_package_and_skills_root_are_rejected(self):
        shutil.rmtree(self.root / 'skills' / 'alpha')
        (self.root / 'skills' / 'alpha').symlink_to(self.root / 'skills' / 'beta')
        self.run_cli('add', 'alpha', '--apply', expected=2)
        self.run_cli('add', '--all', '--apply', expected=2)
        (self.root / 'skills' / 'alpha').unlink()
        (self.root / 'skills').rename(self.root / 'moved-skills')
        (self.root / 'skills').symlink_to(self.root / 'moved-skills')
        self.run_cli('add', 'beta', '--apply', expected=2)

    def test_same_name_file_directory_or_foreign_link_is_never_overwritten(self):
        self.directory.mkdir(parents=True)
        target = self.directory / 'beta'
        for kind in ('file', 'dir', 'foreign', 'dangling'):
            with self.subTest(kind=kind):
                if kind == 'file':
                    target.write_text('keep')
                elif kind == 'dir':
                    target.mkdir()
                else:
                    target.symlink_to(self.base / kind)
                before = self.snapshot()
                self.run_cli('add', 'alpha', 'beta', '--apply', expected=2)
                self.run_cli('remove', 'alpha', 'beta', '--apply', expected=2)
                self.assertEqual(self.snapshot(), before)
                if kind == 'dir':
                    target.rmdir()
                else:
                    target.unlink()

    def test_remove_preview_and_missing_name_are_no_ops(self):
        self.add()
        before = self.snapshot()
        self.run_cli('remove', 'alpha')
        self.run_cli('remove', 'missing', '--apply')
        self.assertEqual(self.snapshot(), before)

    def test_remove_never_deletes_source_and_keeps_empty_directory_and_registration(self):
        self.add()
        self.run_cli('remove', 'alpha', '--apply')
        self.assertFalse((self.directory / 'alpha').is_symlink())
        self.assertTrue((self.root / 'skills' / 'alpha' / 'SKILL.md').is_file())
        self.assertTrue(self.directory.is_dir())
        self.assertEqual(cli.read_registry(self.root)[1], [self.location])

    def test_remove_all_includes_dangling_links_and_keeps_foreign_contents(self):
        self.add('alpha', 'beta')
        shutil.rmtree(self.root / 'skills' / 'beta')
        foreign = self.make_link('foreign', self.base / 'absent')
        (self.directory / 'keep').write_text('keep')
        self.assertIn('悬空链接', self.run_cli('list').stdout)
        self.run_cli('remove', '--all', '--apply')
        self.assertEqual(sorted(p.name for p in self.directory.iterdir()), ['foreign', 'keep'])
        self.assertTrue(foreign.is_symlink())

    def test_remove_does_not_require_source_tree(self):
        self.make_link()
        shutil.rmtree(self.root / 'skills')
        self.run_cli('remove', 'alpha', '--apply')
        self.assertFalse((self.directory / 'alpha').is_symlink())
        self.assertFalse(self.registry.exists())

    def test_chain_and_wrong_skill_targets_are_foreign(self):
        middle = self.base / 'middle'
        middle.symlink_to(self.root / 'skills' / 'alpha')
        for target in (middle, self.root / 'skills' / 'beta',
                       str(self.root / 'skills') + '/beta/../alpha'):
            with self.subTest(target=target):
                link = self.make_link(target=target)
                self.run_cli('remove', 'alpha', '--apply', expected=2)
                self.assertTrue(link.is_symlink())
                link.unlink()

    def test_list_reports_foreign_real_contents_and_invalid_source(self):
        self.make_link()
        self.make_link('foreign', self.base / 'missing')
        (self.directory / 'file').write_text('keep')
        (self.root / 'skills' / 'alpha' / 'SKILL.md').unlink()
        output = self.run_cli('list').stdout
        for status in ('其它链接', '其它内容', '源异常', '未登记'):
            self.assertIn(status, output)

    def test_list_stale_location_is_read_only(self):
        self.add()
        shutil.rmtree(self.repo)
        before = self.snapshot()
        self.assertIn('位置不存在', self.run_cli('list', repo=False).stdout)
        self.assertEqual(self.snapshot(), before)

    def test_forget_only_changes_registry_and_is_idempotent(self):
        self.add()
        link = self.directory / 'alpha'
        before = self.snapshot()
        self.run_cli('forget')
        self.assertEqual(self.snapshot(), before)
        self.run_cli('forget', '--apply')
        self.assertTrue(link.is_symlink())
        self.assertEqual(cli.read_registry(self.root)[1], [])
        before = self.snapshot()
        self.run_cli('forget', '--apply')
        self.assertEqual(self.snapshot(), before)

    def test_forget_missing_and_replaced_locations(self):
        self.add()
        shutil.rmtree(self.repo)
        self.run_cli('forget', '--apply')
        self.assertEqual(cli.read_registry(self.root)[1], [])
        self.repo.mkdir()
        self.add()
        shutil.rmtree(self.repo)
        elsewhere = self.base / 'elsewhere'
        elsewhere.mkdir()
        self.repo.symlink_to(elsewhere)
        self.run_cli('forget', '--apply')
        self.assertEqual(cli.read_registry(self.root)[1], [])
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_forget_can_remove_record_of_cyclic_repo_symlink(self):
        self.add()
        shutil.rmtree(self.repo)
        self.repo.symlink_to(self.repo)
        self.run_cli('forget', '--apply')
        self.assertEqual(cli.read_registry(self.root)[1], [])
        self.assertTrue(self.repo.is_symlink())

    def test_multiple_repos_and_directories_are_independently_registered(self):
        self.add()
        self.run_cli('add', 'beta', '--skills-dir', '.claude/skills', '--apply')
        other = self.base / 'other'
        other.mkdir()
        location = cli.link_location(str(other), 'custom')
        cli.apply_link_plan(self.root, cli.build_link_plan(self.root, 'add', location, ['alpha'], False))
        self.assertEqual(len(cli.read_registry(self.root)[1]), 3)
        output = self.run_cli('list', repo=False).stdout
        for directory in (self.directory, self.repo / '.claude/skills', other / 'custom'):
            self.assertIn(str(directory), output)
        self.run_cli('forget', '--skills-dir', '.claude/skills', '--apply')
        self.assertEqual(len(cli.read_registry(self.root)[1]), 2)

    def test_parent_directory_links_and_link_directory_are_rejected(self):
        outside = self.base / 'outside'
        outside.mkdir()
        (self.repo / '.agents').symlink_to(outside)
        for op in ('add', 'remove'):
            self.run_cli(op, 'alpha', '--apply', expected=2)
        self.run_cli('list', expected=2)
        (self.repo / '.agents').unlink()
        (self.repo / '.agents').mkdir()
        self.directory.symlink_to(outside)
        self.run_cli('list', expected=2)
        self.run_cli('add', 'alpha', '--apply', expected=2)
        self.assertEqual(list(outside.iterdir()), [])

    def test_repository_root_alias_is_normalized(self):
        alias = self.base / 'alias'
        alias.symlink_to(self.repo)
        location = cli.link_location(str(alias), '.agents/skills')
        self.assertEqual(location, self.location)
        cli.apply_link_plan(self.root, cli.build_link_plan(self.root, 'add', location, ['alpha'], False))
        self.assertEqual(cli.read_registry(self.root)[1], [self.location])

    def test_registered_root_redirection_is_rejected_on_list(self):
        self.add()
        shutil.rmtree(self.repo)
        other = self.base / 'other'
        other.mkdir()
        self.repo.symlink_to(other)
        self.run_cli('list', repo=False, expected=2)

    def test_unsafe_names_and_directories_are_rejected(self):
        for name in ('../escape', '.', '..', 'a/b', 'a\\b'):
            self.run_cli('add', name, '--apply', expected=2)
        for directory in ('', '../escape', '/absolute', '.', 'nested/../../escape'):
            self.run_cli('add', 'alpha', '--skills-dir', directory, '--apply', expected=2)
        self.assertFalse(self.registry.exists())

    def test_factory_skills_directory_is_rejected(self):
        self.repo = self.root
        for directory in ('skills', 'skills/alpha'):
            for operation in ('list', 'add', 'remove'):
                args = [] if operation == 'list' else ['alpha', '--apply']
                self.run_cli(operation, *args, '--skills-dir', directory, expected=2)

    def test_factory_location_case_aliases(self):
        if not (self.root / 'SKILLS').exists():
            self.skipTest('filesystem distinguishes path case')
        self.repo = self.root
        self.run_cli('add', 'alpha', '--skills-dir', 'SKILLS/alpha', '--apply', expected=2)
        self.run_cli('add', 'alpha', '--apply')
        self.run_cli('add', 'alpha', '--skills-dir', '.AGENTS/SKILLS', '--apply')
        self.assertFalse(self.registry.exists())
        self.registry.parent.mkdir()
        alias = cli.link_location(str(self.root), '.AGENTS/SKILLS')
        self.registry.write_bytes(cli.encode_registry([alias]))
        self.assertEqual(self.run_cli('list', repo=False).stdout.count('链接位置 '), 1)

    def test_factory_repository_case_alias_accepts_existing_relative_link(self):
        self.repo = self.root.with_name(self.root.name.upper())
        if not self.repo.exists():
            self.skipTest('filesystem distinguishes path case')
        directory = self.root / '.agents/skills'
        directory.mkdir(parents=True)
        link = directory / 'alpha'
        link.symlink_to('../../skills/alpha')
        before = self.snapshot()
        self.run_cli('add', 'alpha', '--apply')
        self.assertEqual(self.snapshot(), before)
        self.assertIn('有效链接', self.run_cli('list').stdout)

    def test_factory_repository_case_alias_creates_relative_custom_link(self):
        self.repo = self.root.with_name(self.root.name.upper())
        if not self.repo.exists():
            self.skipTest('filesystem distinguishes path case')
        self.run_cli('add', 'alpha', '--skills-dir', 'custom/skills', '--apply')
        self.assertEqual(os.readlink(self.root / 'custom/skills/alpha'), '../../skills/alpha')
        before = self.snapshot()
        self.repo = self.root
        self.run_cli('add', 'alpha', '--skills-dir', 'custom/skills', '--apply')
        self.assertEqual(self.snapshot(), before)
        self.run_cli('forget', '--skills-dir', 'custom/skills', '--apply')
        self.assertEqual(cli.read_registry(self.root)[1], [])
        moved = self.base / 'moved factory'
        self.root.rename(moved)
        self.assertTrue((moved / 'custom/skills/alpha/SKILL.md').is_file())

    def test_factory_custom_location_registers_and_can_be_forgotten(self):
        self.repo = self.root
        self.run_cli('add', 'alpha', '--skills-dir', 'custom/skills', '--apply')
        link = self.root / 'custom/skills/alpha'
        self.assertEqual(os.readlink(link), '../../skills/alpha')
        self.assertEqual(len(cli.read_registry(self.root)[1]), 1)
        self.assertIn(str(link.parent), self.run_cli('list', repo=False).stdout)
        self.run_cli('forget', '--skills-dir', 'custom/skills', '--apply')
        self.assertTrue(link.is_symlink())
        self.assertEqual(cli.read_registry(self.root)[1], [])

    def test_invalid_factory_default_does_not_hide_registered_locations(self):
        self.add()
        (self.root / '.agents').mkdir()
        (self.root / '.agents/skills').write_text('not a directory')
        result = self.run_cli('list', repo=False, expected=2)
        self.assertIn(str(self.directory), result.stdout)
        self.assertIn('有效链接', result.stdout)
        self.assertIn('.agents/skills', result.stderr)

    def test_cyclic_factory_default_does_not_hide_registered_locations(self):
        self.add()
        self.repo = self.root
        self.run_cli('add', 'beta', '--skills-dir', 'custom/skills', '--apply')
        agents = self.root / '.agents'
        default = agents / 'skills'
        for cyclic in (agents, default):
            with self.subTest(cyclic=cyclic):
                cyclic.parent.mkdir(exist_ok=True)
                cyclic.symlink_to(cyclic.name)
                result = self.run_cli('list', repo=False, expected=2)
                self.assertIn(str(self.directory), result.stdout)
                self.assertIn(str(self.root / 'custom/skills'), result.stdout)
                self.assertEqual(result.stdout.count('有效链接'), 2)
                self.assertIn(str(cyclic), result.stderr)
                cyclic.unlink()

    def test_cyclic_factory_default_case_alias_does_not_hide_registered_locations(self):
        if not (self.root / 'SKILLS').exists():
            self.skipTest('filesystem distinguishes path case')
        self.repo = self.root
        alias = cli.link_location(str(self.root), '.AGENTS/SKILLS')
        self.run_cli('add', 'beta', '--skills-dir', str(alias.directory), '--apply')
        self.assertEqual(cli.read_registry(self.root)[1], [alias])

        self.repo = self.base / 'z-consumer'
        self.repo.mkdir()
        self.run_cli('add', 'alpha', '--apply')
        default = self.root / '.agents/skills'
        for cyclic, reported in ((alias.path, default), (alias.path.parent, default.parent)):
            with self.subTest(cyclic=cyclic):
                shutil.rmtree(cyclic)
                cyclic.symlink_to(cyclic.name)
                result = self.run_cli('list', repo=False, expected=2)
                self.assertIn(str(self.repo / '.agents/skills'), result.stdout)
                self.assertIn('有效链接 "alpha"', result.stdout)
                self.assertIn(f'{reported}\n', result.stderr)
                self.assertEqual(result.stdout.count('链接位置 '), 2)
                cyclic.unlink()

    def test_default_registration_deduplicates_and_forget_keeps_discovery(self):
        self.repo = self.root
        self.registry.parent.mkdir()
        default = cli.link_location(str(self.root), '.agents/skills')
        self.registry.write_bytes(cli.encode_registry([default]))
        output = self.run_cli('list', repo=False).stdout
        self.assertEqual(output.count('链接位置 '), 1)
        self.run_cli('forget', '--apply')
        self.assertIn(str(default.path), self.run_cli('list', repo=False).stdout)

    def test_factory_remove_all_previews_and_removes_tracked_link(self):
        self.repo = self.root
        directory = self.root / '.agents/skills'
        directory.mkdir(parents=True)
        link = directory / 'alpha'
        link.symlink_to('../../skills/alpha')
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        subprocess.run(['git', '-C', str(self.root), 'add', '.agents/skills/alpha'], check=True)
        preview = self.run_cli('remove', '--all').stdout
        self.assertIn(str(link), preview)
        self.assertTrue(link.is_symlink())
        self.run_cli('remove', '--all', '--apply')
        self.assertFalse(link.is_symlink())
        self.assertTrue((self.root / 'skills/alpha/SKILL.md').is_file())

    def test_missing_repo_is_rejected_without_creation(self):
        shutil.rmtree(self.repo)
        self.run_cli('add', 'alpha', '--apply', expected=2)
        self.assertFalse(self.repo.exists())

    def test_registry_corruption_and_unsafe_shapes_are_never_overwritten(self):
        self.registry.parent.mkdir()
        records = [b'{bad', b'[]', b'{"version":2,"locations":[]}',
                   b'{"version":true,"locations":[]}',
                   json.dumps({'version': 1, 'locations': [{'repo': str(self.repo),
                                                          'directory': '../escape'}]}).encode()]
        for data in records:
            with self.subTest(data=data):
                self.registry.write_bytes(data)
                before = self.snapshot()
                self.run_cli('add', 'alpha', '--apply', expected=2)
                self.run_cli('list', repo=False, expected=2)
                self.assertEqual(self.snapshot(), before)

    def test_state_directory_and_registry_symlinks_are_rejected(self):
        outside = self.base / 'outside'
        outside.mkdir()
        self.registry.parent.symlink_to(outside)
        self.run_cli('add', 'alpha', '--apply', expected=2)
        self.registry.parent.unlink()
        self.registry.parent.mkdir()
        self.registry.symlink_to(outside / 'missing')
        self.run_cli('add', 'alpha', '--apply', expected=2)
        self.assertEqual(list(outside.iterdir()), [])

    def test_argument_contracts(self):
        for op, args in (('add', []), ('remove', []), ('add', ['alpha', '--all']),
                         ('remove', ['alpha', '--all']), ('list', ['--apply'])):
            self.run_cli(op, *args, expected=2)
        self.run_cli('list', '--skills-dir', 'custom', repo=False, expected=2)
        self.run_cli('add', 'alpha', repo=False, expected=2)

    def test_control_characters_in_names_are_escaped_in_output(self):
        name = 'line\nbreak'
        self.skill(name)
        output = self.run_cli('add', name).stdout
        self.assertIn('line\\nbreak', output)
        self.assertNotIn('line\nbreak', output)

    def test_link_creation_failure_rolls_back_all_new_directories(self):
        original = Path.symlink_to
        def fail_beta(path, *args, **kwargs):
            if path.name == 'beta':
                raise OSError('injected link creation failure')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'symlink_to', fail_beta):
            with self.assertRaisesRegex(cli.ApplyError, '已回滚'):
                cli.apply_link_plan(self.root, self.plan())
        self.assertFalse((self.repo / '.agents').exists())
        self.assertFalse(self.registry.exists())

    def test_remove_failure_restores_exact_link_text(self):
        relative = os.path.relpath(self.root / 'skills' / 'alpha', self.directory)
        alpha = self.make_link(target=relative)
        self.make_link('beta')
        original = Path.unlink
        def fail_beta(path, *args, **kwargs):
            if path == self.directory / 'beta':
                raise OSError('injected unlink failure')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'unlink', fail_beta):
            with self.assertRaisesRegex(cli.ApplyError, '已回滚'):
                cli.apply_link_plan(self.root, self.plan('remove'))
        self.assertEqual(os.readlink(alpha), relative)
        self.assertTrue((self.directory / 'beta').is_symlink())

    def test_registry_write_failure_rolls_back_new_links_and_state(self):
        with patch.object(cli, 'write_registry', side_effect=OSError('injected registry failure')):
            with self.assertRaisesRegex(cli.ApplyError, '已回滚'):
                cli.apply_link_plan(self.root, self.plan())
        self.assertFalse(self.directory.exists())
        self.assertFalse(self.registry.parent.exists())

    def test_failure_after_registry_replace_restores_original_bytes(self):
        self.add()
        raw = self.registry.read_bytes()
        other = cli.link_location(str(self.repo), 'custom')
        plan = cli.build_link_plan(self.root, 'add', other, ['beta'], False)
        original = cli.write_registry
        calls = 0
        def fail_once(path, data):
            nonlocal calls
            calls += 1
            original(path, data)
            if calls == 1:
                raise OSError('injected after replace')
        with patch.object(cli, 'write_registry', fail_once):
            with self.assertRaisesRegex(cli.ApplyError, '已回滚'):
                cli.apply_link_plan(self.root, plan)
        self.assertEqual(self.registry.read_bytes(), raw)
        self.assertFalse(other.path.exists())
        self.assertTrue((self.directory / 'alpha').is_symlink())

    def test_execution_rechecks_plan_before_writing(self):
        plan = self.plan()
        self.make_link('beta', self.base / 'foreign')
        with self.assertRaises(cli.SyncError):
            cli.apply_link_plan(self.root, plan)
        self.assertFalse((self.directory / 'alpha').is_symlink())

    def test_source_change_after_plan_blocks_entire_batch(self):
        plan = self.plan()
        (self.root / 'skills' / 'beta' / 'SKILL.md').write_text('invalid')
        with self.assertRaises(cli.SyncError):
            cli.apply_link_plan(self.root, plan)
        self.assertFalse(self.directory.exists())

    def test_recovery_failure_retains_journal_and_reports_location(self):
        original_unlink = Path.unlink
        original_mkdtemp = tempfile.mkdtemp
        transactions = []
        def capture(*args, **kwargs):
            result = original_mkdtemp(*args, **kwargs)
            transactions.append(Path(result))
            self.addCleanup(shutil.rmtree, result, True)
            return result
        def fail_alpha(path, *args, **kwargs):
            if path == self.directory / 'alpha':
                raise OSError('injected recovery failure')
            return original_unlink(path, *args, **kwargs)
        with patch.object(cli.tempfile, 'mkdtemp', capture), \
             patch.object(cli, 'write_registry', side_effect=OSError('registry failure')), \
             patch.object(Path, 'unlink', fail_alpha):
            with self.assertRaisesRegex(cli.ApplyError, '恢复未完成') as caught:
                cli.apply_link_plan(self.root, self.plan())
        self.assertEqual(len(transactions), 1)
        journal = json.loads((transactions[0] / 'recovery.json').read_text())
        self.assertEqual(journal['before'], {'alpha': None, 'beta': None})
        self.assertIn(str(transactions[0]), str(caught.exception))

    def test_preparation_failure_never_touches_links_or_state(self):
        before = self.snapshot()
        with patch.object(Path, 'write_text', side_effect=OSError('journal failure')):
            with self.assertRaises(OSError):
                cli.apply_link_plan(self.root, self.plan())
        self.assertEqual(self.snapshot(), before)

    def test_preparation_interrupt_does_not_claim_retained_recovery_data(self):
        with patch.object(Path, 'write_text', side_effect=KeyboardInterrupt):
            with self.assertRaisesRegex(cli.ApplyError, '准备中断'):
                cli.apply_link_plan(self.root, self.plan())
        self.assertFalse(self.directory.exists())
        self.assertFalse(self.registry.exists())

    def test_forget_write_failure_preserves_registration_and_links(self):
        self.add()
        before = self.snapshot()
        plan = self.plan('forget', names=())
        with patch.object(cli, 'write_registry', side_effect=OSError('injected failure')):
            with self.assertRaisesRegex(cli.ApplyError, '已回滚'):
                cli.apply_link_plan(self.root, plan)
        self.assertEqual(self.snapshot(), before)

    def test_new_registry_replacement_then_failure_restores_absence(self):
        original = cli.write_registry
        def fail_after_replace(path, data):
            original(path, data)
            raise OSError('injected after new registry replace')
        with patch.object(cli, 'write_registry', fail_after_replace):
            with self.assertRaisesRegex(cli.ApplyError, '已回滚'):
                cli.apply_link_plan(self.root, self.plan())
        self.assertFalse(self.registry.parent.exists())
        self.assertFalse((self.repo / '.agents').exists())

    def test_registration_does_not_authorize_deleting_replacement(self):
        self.add()
        link = self.directory / 'alpha'
        link.unlink()
        link.mkdir()
        (link / 'important').write_text('keep')
        before = self.snapshot()
        self.run_cli('remove', 'alpha', '--apply', expected=2)
        self.assertEqual(self.snapshot(), before)
        self.run_cli('remove', '--all', '--apply')
        self.assertEqual(self.snapshot(), before)

    def test_repository_move_keeps_absolute_links_readable(self):
        self.add()
        moved = self.base / 'moved-consumer'
        self.repo.rename(moved)
        link = moved / self.location.directory / 'alpha'
        self.assertTrue((link / 'SKILL.md').is_file())
        self.assertIn('位置不存在', self.run_cli('list', repo=False).stdout)

    def test_interruption_keeps_recovery_information(self):
        original = tempfile.mkdtemp
        transactions = []
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            transactions.append(Path(result))
            self.addCleanup(shutil.rmtree, result, True)
            return result
        with patch.object(cli.tempfile, 'mkdtemp', capture), \
             patch.object(Path, 'symlink_to', side_effect=KeyboardInterrupt):
            with self.assertRaisesRegex(cli.ApplyError, '操作中断'):
                cli.apply_link_plan(self.root, self.plan())
        self.assertTrue((transactions[0] / 'recovery.json').is_file())


if __name__ == '__main__':
    unittest.main()
