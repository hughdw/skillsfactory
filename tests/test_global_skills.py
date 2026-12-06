"""Exercise user-level Skill operations in isolated directories."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import errno
import importlib.util
import io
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
CONFIG = SCRIPT.parents[1] / 'config' / 'global-skills.json'
SPEC = importlib.util.spec_from_file_location('skills_factory_global_test', SCRIPT)
cli = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = cli
SPEC.loader.exec_module(cli)


class GlobalSkillsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.home = self.base / 'test home'
        self.home.mkdir()
        self.repo = self.base / 'factory'
        self.script = self.repo / 'scripts' / SCRIPT.name
        self.script.parent.mkdir(parents=True)
        shutil.copy2(SCRIPT, self.script)
        config = self.repo / 'config' / CONFIG.name
        config.parent.mkdir()
        shutil.copy2(CONFIG, config)
        self.library = self.repo / 'global-skills'
        self.claude = self.home / '.claude/skills'
        self.shared = self.home / '.agents/skills'
        self.antigravity = self.home / '.gemini/config/skills'
        self.legacy = self.home / '.gemini/antigravity-cli/skills'

    def skill(self, directory, name='foo', text='example'):
        path = directory / name
        path.mkdir(parents=True)
        (path / 'SKILL.md').write_text(text, encoding='utf-8')
        return path

    def run_cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, str(self.script), 'global-skills', *args],
                                cwd=self.script.parent, env={**os.environ, 'HOME': str(self.home)},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_inventory_move_and_links_round_trip(self):
        source = self.skill(self.legacy, text='selected')
        other = self.skill(self.claude, text='other version')
        nested = self.skill(self.legacy / 'group', 'nested-skill')
        (self.legacy / 'outside').symlink_to(other)
        dangling = self.legacy / 'dangling'
        dangling.symlink_to(self.base / 'missing')
        inventory = self.run_cli('list').stdout
        self.assertEqual(inventory.count('实体 Skill "foo"'), 2)
        self.assertIn('外部有效链接 "outside"', inventory)
        self.assertIn('外部悬空链接 "dangling"', inventory)
        self.assertNotIn(nested.name, inventory)
        self.assertIn('原位回链', self.run_cli('move', '--from', str(self.legacy), 'foo').stdout)
        self.assertFalse(self.library.exists())
        self.assertFalse(source.is_symlink())

        self.run_cli('move', '--from', str(self.legacy), 'foo', '--apply')
        target = self.library / 'foo'
        self.assertEqual(source.readlink(), target)
        self.assertEqual((target / 'SKILL.md').read_text(), 'selected')
        self.assertEqual((other / 'SKILL.md').read_text(), 'other version')
        self.assertIn('库内 Skill "foo"', self.run_cli('list').stdout)
        self.assertIn('库内有效链接 "foo"', self.run_cli('list').stdout)
        self.run_cli('move', '--from', str(self.legacy), 'foo', '--apply')

        add = ('link', 'add', 'foo', '--agent', 'codex', '--agent', 'antigravity')
        self.run_cli(*add)
        self.assertFalse(self.shared.exists())
        self.run_cli(*add, '--apply')
        self.assertEqual((self.shared / 'foo').readlink(), target)
        self.assertEqual((self.antigravity / 'foo').readlink(), target)
        self.run_cli(*add, '--apply')
        self.run_cli('link', 'remove', 'foo', '--dir', str(self.legacy), '--apply')
        self.assertFalse(source.is_symlink())
        self.assertTrue(target.is_dir())
        self.run_cli('link', 'remove', 'foo', '--agent', 'codex', '--agent', 'antigravity', '--apply')
        self.assertFalse((self.shared / 'foo').is_symlink())
        self.assertFalse((self.antigravity / 'foo').is_symlink())

    def test_conflicts_abort_entire_preflight(self):
        foo = self.skill(self.claude)
        bar = self.skill(self.claude, 'bar')
        self.library.mkdir()
        occupied = self.library / 'bar'
        occupied.symlink_to(self.base / 'missing')
        self.run_cli('move', '--from', str(self.claude), 'foo', 'bar', '--apply', expected=2)
        self.assertFalse(foo.is_symlink())
        self.assertFalse(bar.is_symlink())
        self.assertFalse((self.library / 'foo').exists())
        self.assertTrue(occupied.is_symlink())
        target = self.skill(self.library)
        result = self.run_cli('link', 'add', 'foo', '--agent', 'codex', '--agent', 'claude-code', '--apply', expected=2)
        self.assertIn(f'链接位置已被实体目录或文件占用：{cli.display(foo)}', result.stderr)
        self.assertIn(f'预期链接：{cli.display(foo)} → {cli.display(target)}', result.stderr)
        self.assertIn('技能扫描范围之外', result.stderr)
        self.assertFalse(self.shared.exists())
        self.assertFalse(foo.is_symlink())
        self.assertEqual((foo / 'SKILL.md').read_text(), 'example')
        self.claude.joinpath('chain').symlink_to(target)
        alias = self.claude / 'alias'
        alias.symlink_to(self.claude / 'chain')
        self.run_cli('link', 'remove', 'alias', '--agent', 'claude-code', '--apply', expected=2)
        self.assertTrue(alias.is_symlink())
        self.run_cli('move', '--from', str(self.claude), 'chain', '--apply', expected=2)
        self.assertTrue(target.is_dir())

    def test_config_override_custom_agent_and_alias_deduplication(self):
        target = self.skill(self.library)
        self.shared.mkdir(parents=True)
        alias = self.home / 'alias'
        alias.symlink_to(self.shared, target_is_directory=True)
        config = self.base / 'custom.json'
        config.write_text(json.dumps({'agents': {
            'first': {'directory': str(self.shared)},
            'second': {'directory': str(alias), 'scan': [str(self.shared)]},
        }}), encoding='utf-8')
        options = ('--config', str(config))
        inventory = self.run_cli(*options, 'list').stdout
        self.assertEqual(inventory.count('用户级技能目录'), 1)
        self.assertIn('first, second', inventory)
        output = self.run_cli(*options, 'link', 'add', 'foo', '--agent', 'first', '--agent', 'second', '--apply').stdout
        self.assertEqual(output.count('已创建软链接'), 1)
        self.assertEqual((self.shared / 'foo').readlink(), target)
        self.run_cli(*options, 'link', 'add', 'foo', '--agent', 'codex', expected=2)
        self.run_cli(*options, 'link', 'remove', 'foo', '--dir', str(self.claude), expected=2)

    def test_remove_dangling_direct_link_without_creating_directories(self):
        self.shared.mkdir(parents=True)
        path = self.shared / 'foo'
        path.symlink_to(os.path.relpath(self.library / 'foo', self.shared))
        self.assertIn('库内悬空链接 "foo"', self.run_cli('list').stdout)
        self.run_cli('link', 'remove', 'foo', '--agent', 'codex', '--agent', 'claude-code', '--apply')
        self.assertFalse(path.is_symlink())
        self.assertFalse(self.library.exists())
        self.assertFalse(self.claude.exists())

    def test_move_rolls_back_or_preserves_skill_on_backlink_failure(self):
        for occupied in (False, True):
            with self.subTest(occupied=occupied):
                source = self.skill(self.shared, f'foo-{occupied}')
                target = self.library / source.name
                move = cli.plan_global_move(source, target, {self.shared: ['codex']})

                def fail_back_link(_move, _info):
                    if occupied:
                        source.mkdir()
                    raise PermissionError('injected')

                with patch.object(cli, 'back_link', side_effect=fail_back_link):
                    with self.assertRaisesRegex(cli.ApplyError, '恢复失败' if occupied else '已恢复来源'):
                        cli.apply_global_move(move)
                retained = target if occupied else source
                self.assertEqual((retained / 'SKILL.md').read_text(), 'example')
                if occupied:
                    self.assertEqual(list(source.iterdir()), [])
                else:
                    self.assertFalse(target.exists())

    def test_move_preserves_empty_destination_created_after_preflight(self):
        source = self.skill(self.shared)
        target = self.library / source.name
        move = cli.plan_global_move(source, target, {self.shared: ['codex']})
        target.mkdir(parents=True)
        with self.assertRaises(FileExistsError):
            cli.apply_global_move(move)
        self.assertEqual(list(target.iterdir()), [])
        self.assertEqual((source / 'SKILL.md').read_text(), 'example')

    def test_cross_filesystem_stage_and_rollback(self):
        original_rename = cli.rename_exclusive
        for fail in (False, True):
            with self.subTest(fail=fail):
                source = self.skill(self.shared, f'foo-{fail}')
                target = self.library / source.name
                (source / 'resource').symlink_to('SKILL.md')
                move = cli.plan_global_move(source, target, {self.shared: ['codex']})

                def simulate_exdev(old, new):
                    if (old, new) == (source, target):
                        raise OSError(errno.EXDEV, 'injected')
                    original_rename(old, new)

                with patch.object(cli, 'rename_exclusive', side_effect=simulate_exdev):
                    if fail:
                        with patch.object(cli, 'back_link', side_effect=PermissionError('injected')):
                            with self.assertRaisesRegex(cli.ApplyError, '已恢复来源'):
                                cli.apply_global_move(move)
                    else:
                        cli.apply_global_move(move)
                retained = source if fail else target
                self.assertEqual((retained / 'resource').readlink(), Path('SKILL.md'))
                self.assertEqual((retained / 'resource').read_text(), 'example')
                if fail:
                    self.assertFalse(target.exists())
                else:
                    self.assertEqual(source.readlink(), target)
                self.assertFalse(list(self.shared.glob('.skills-factory-move-*')))
                self.assertFalse(list(self.library.glob('.skills-factory-move-*')))

    def test_uninstall_previews_and_backs_up_only_the_selected_installation(self):
        source = self.skill(self.claude, text='local version')
        (source / 'resource').symlink_to('SKILL.md')
        other = self.skill(self.antigravity, text='other version')
        target = self.skill(self.library, text='library version')
        backups = self.repo / '.skills-factory/global-skill-backups'
        command = ('uninstall', 'foo', '--agent', 'claude-code')
        self.assertIn('备份', self.run_cli(*command).stdout)
        self.assertFalse(backups.exists())
        self.assertTrue(source.is_dir())

        result = self.run_cli(*command, '--apply')
        backup, = backups.glob('*/foo')
        self.assertIn(str(backup), result.stdout)
        self.assertFalse(source.exists())
        self.assertEqual((backup / 'resource').read_text(), 'local version')
        self.assertTrue((backup / 'resource').is_symlink())
        self.assertEqual((other / 'SKILL.md').read_text(), 'other version')
        self.assertEqual((target / 'SKILL.md').read_text(), 'library version')
        self.run_cli(*command, '--apply')
        self.assertEqual(list(backups.glob('*/foo')), [backup])
        self.skill(self.claude, text='new installation')
        self.run_cli(*command, '--apply')
        self.assertEqual({(path / 'SKILL.md').read_text() for path in backups.glob('*/foo')},
                         {'local version', 'new installation'})

    def test_uninstall_backs_up_across_filesystems(self):
        source = self.skill(self.claude, text='local version')
        backups = self.repo / '.skills-factory/global-skill-backups'
        original_rename = cli.rename_exclusive
        command = ('global-skills', 'uninstall', 'foo', '--agent', 'claude-code', '--apply')

        def simulate_exdev(old, new):
            if old == source and new.is_relative_to(backups):
                raise OSError(errno.EXDEV, 'injected')
            original_rename(old, new)

        with (patch.dict(os.environ, HOME=str(self.home)),
              patch.object(cli, 'rename_exclusive', side_effect=simulate_exdev),
              redirect_stdout(io.StringIO())):
            self.assertEqual(cli.run_global_skills(self.repo, cli.parse_args(command)), 0)
        backup, = backups.glob('*/foo')
        self.assertEqual((backup / 'SKILL.md').read_text(), 'local version')
        self.assertEqual(list(self.claude.iterdir()), [])
        self.assertEqual(list(backup.parent.iterdir()), [backup])

    def test_replace_previews_and_switches_multiple_installations(self):
        source = self.skill(self.claude, text='local version')
        other = self.skill(self.antigravity, text='other version')
        target = self.skill(self.library, text='library version')
        backups = self.repo / '.skills-factory/global-skill-backups'
        command = ('link', 'replace', 'foo', '--agent', 'claude-code', '--agent', 'antigravity')
        preview = self.run_cli(*command).stdout
        self.assertEqual(preview.count('创建软链接'), 2)
        self.assertFalse(source.is_symlink())
        self.assertFalse(backups.exists())
        self.run_cli(*command, '--apply')
        self.assertEqual(source.readlink(), target)
        self.assertEqual(other.readlink(), target)
        self.assertEqual({(path / 'SKILL.md').read_text() for path in backups.glob('*/foo')},
                         {'local version', 'other version'})
        self.run_cli(*command, '--apply')
        self.assertEqual(len(list(backups.glob('*/foo'))), 2)
        self.assertEqual((target / 'SKILL.md').read_text(), 'library version')

    def test_backup_preflight_rejects_conflicts_before_any_write(self):
        source = self.skill(self.claude)
        target = self.library / 'foo'
        backups = self.repo / '.skills-factory/global-skill-backups'
        self.run_cli('link', 'replace', 'foo', '--agent', 'claude-code', '--apply', expected=2)
        self.skill(self.library)
        foreign = self.shared / 'foo'
        foreign.parent.mkdir(parents=True)
        foreign.symlink_to(self.base / 'missing')
        for command in (('uninstall',), ('link', 'replace')):
            with self.subTest(command=command):
                self.run_cli(*command, 'foo', '--agent', 'claude-code', '--agent', 'codex',
                             '--apply', expected=2)
                self.assertFalse(backups.exists())
                self.assertFalse(source.is_symlink())
                self.assertTrue(foreign.is_symlink())
                self.assertTrue(target.is_dir())
        foreign.unlink()
        foreign.mkdir()
        self.run_cli('uninstall', 'foo', '--agent', 'codex', '--apply', expected=2)
        self.assertTrue(foreign.is_dir())

    def test_backup_rejects_a_root_redirected_into_a_scan_directory(self):
        source = self.skill(self.claude)
        (self.repo / '.skills-factory').symlink_to(self.claude)
        self.run_cli('uninstall', 'foo', '--agent', 'claude-code', '--apply', expected=2)
        self.assertEqual(list(self.claude.iterdir()), [source])

    def test_replace_rolls_back_or_reports_retained_backup(self):
        target = self.skill(self.library)
        original_rename = cli.rename_exclusive
        command = ('global-skills', 'link', 'replace', 'foo', '--dir', str(self.legacy), '--apply')
        for cross_device, occupied in ((False, False), (False, True), (True, False), (True, True)):
            with self.subTest(cross_device=cross_device, occupied=occupied):
                source = self.skill(self.legacy, text='original')
                backups = self.repo / '.skills-factory/global-skill-backups'

                def fail_link(path, destination, **kwargs):
                    if occupied:
                        path.mkdir()
                    raise PermissionError('injected link error')

                def simulate_exdev(old, new):
                    if cross_device and old == source and new.is_relative_to(backups):
                        raise OSError(errno.EXDEV, 'injected')
                    original_rename(old, new)

                errors = io.StringIO()
                with (patch.dict(os.environ, HOME=str(self.home)),
                      patch.object(Path, 'symlink_to', fail_link),
                      patch.object(cli, 'rename_exclusive', side_effect=simulate_exdev),
                      redirect_stdout(io.StringIO()), redirect_stderr(errors)):
                    self.assertEqual(cli.run_global_skills(self.repo, cli.parse_args(command)), 1)
                self.assertEqual((target / 'SKILL.md').read_text(), 'example')
                if occupied:
                    self.assertIn('恢复失败', errors.getvalue())
                    backup, = backups.glob('*/foo')
                    self.assertIn(str(backup), errors.getvalue())
                    self.assertEqual((backup / 'SKILL.md').read_text(), 'original')
                    self.assertEqual(list(source.iterdir()), [])
                    shutil.rmtree(backup.parent)
                else:
                    self.assertIn('已恢复来源', errors.getvalue())
                    self.assertFalse(list(backups.iterdir()))
                    self.assertEqual((source / 'SKILL.md').read_text(), 'original')
                shutil.rmtree(self.legacy)

    def test_runtime_link_failure_keeps_success_and_retry_converges(self):
        target = self.skill(self.library)
        arguments = ['global-skills', 'link', 'add', 'foo', '--agent', 'codex',
                     '--agent', 'antigravity', '--apply']
        original_symlink = Path.symlink_to

        def fail_one(path, destination, **kwargs):
            if path.parent == self.antigravity:
                raise PermissionError('injected')
            original_symlink(path, destination, **kwargs)

        output, errors = io.StringIO(), io.StringIO()
        with (patch.dict(os.environ, HOME=str(self.home)),
              patch.object(Path, 'symlink_to', fail_one),
              redirect_stdout(output), redirect_stderr(errors)):
            self.assertEqual(cli.run_global_skills(self.repo, cli.parse_args(arguments)), 1)
        self.assertIn(f'已创建软链接 {cli.display(self.shared / "foo")}', output.getvalue())
        self.assertIn(f'创建失败 {cli.display(self.antigravity / "foo")}', errors.getvalue())
        self.assertEqual((self.shared / 'foo').readlink(), target)
        self.assertFalse((self.antigravity / 'foo').is_symlink())
        self.run_cli(*arguments[1:])
        self.assertEqual((self.antigravity / 'foo').readlink(), target)


if __name__ == '__main__':
    unittest.main()
