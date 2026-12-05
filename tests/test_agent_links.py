"""Exercise Agent skills directory links in temporary repositories."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'skills_factory.py'
SPEC = importlib.util.spec_from_file_location('skills_factory_agent_links_test', SCRIPT)
cli = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = cli
SPEC.loader.exec_module(cli)


class AgentLinkTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.repo = self.base / 'consumer with spaces'
        self.repo.mkdir()
        self.shared = self.repo / '.agents' / 'skills'
        self.link = self.repo / '.claude' / 'skills'

    def run_cli(self, *args, expected=0, cwd=None, explicit_repo=True):
        command = [sys.executable, str(SCRIPT), 'agent-links', *args]
        if explicit_repo:
            command += ['--repo', str(self.repo)]
        result = subprocess.run(command, cwd=cwd or self.base, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def make_link(self, target='../.agents/skills'):
        self.link.parent.mkdir(exist_ok=True)
        self.link.symlink_to(target, target_is_directory=True)

    def test_claude_lifecycle_with_existing_skill_link(self):
        preview = self.run_cli('add', 'claude-code').stdout
        self.assertIn('创建目录', preview)
        self.assertIn('../.agents/skills', preview)
        self.assertEqual(list(self.repo.iterdir()), [])

        self.run_cli('add', 'claude-code', '--apply')
        self.assertEqual(os.readlink(self.link), '../.agents/skills')
        self.assertIn('有效链接', self.run_cli('list').stdout)
        inode = self.link.lstat().st_ino
        self.run_cli('add', 'claude-code', '--apply')
        self.assertEqual(self.link.lstat().st_ino, inode)

        factory = self.base / 'factory'
        script = factory / 'scripts' / SCRIPT.name
        script.parent.mkdir(parents=True)
        shutil.copy2(SCRIPT, script)
        source = factory / 'skills' / 'example'
        source.mkdir(parents=True)
        (source / 'SKILL.md').write_text('---\nname: example\ndescription: Test skill\n---\n', encoding='utf-8')
        result = subprocess.run([sys.executable, str(script), 'links', 'add', '--repo',
                                 str(self.repo), 'example', '--apply'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        skill = self.shared / 'example'
        self.assertTrue((self.link / skill.name / 'SKILL.md').samefile(source / 'SKILL.md'))
        registry = factory / '.skills-factory' / 'registry.json'
        registered = registry.read_bytes()
        self.run_cli('remove', 'claude-code')
        self.assertTrue(self.link.is_symlink())
        self.run_cli('remove', 'claude-code', '--apply')
        self.assertFalse(self.link.is_symlink())
        self.assertTrue(self.link.parent.is_dir())
        self.assertEqual(skill.readlink(), source)
        self.assertEqual(registry.read_bytes(), registered)
        self.run_cli('remove', 'claude-code', '--apply')

    def test_manual_dangling_link_can_be_repaired_and_removed(self):
        self.make_link(self.shared)
        inode = self.link.lstat().st_ino
        status = self.run_cli('list').stdout
        self.assertIn('悬空链接', status)
        self.assertIn('antigravity 直接读取共享技能目录：缺失', status)
        self.assertIn('保留现有软链接', self.run_cli('add', 'claude-code').stdout)
        self.assertFalse(self.shared.exists())

        self.run_cli('add', 'claude-code', '--apply')
        self.assertTrue(self.shared.is_dir())
        self.assertEqual(self.link.lstat().st_ino, inode)
        self.assertEqual(self.link.readlink(), self.shared)
        self.shared.rmdir()
        self.run_cli('remove', 'claude-code', '--apply')
        self.assertFalse(self.link.is_symlink())
        self.assertFalse(self.shared.exists())

    def test_real_claude_skills_and_chained_links_are_preserved(self):
        self.link.mkdir(parents=True)
        existing = self.link / 'local-skill'
        existing.mkdir()
        self.run_cli('add', 'claude-code', '--apply', expected=2)
        self.run_cli('remove', 'claude-code', '--apply', expected=2)
        self.assertTrue(existing.is_dir())
        self.assertFalse(self.shared.exists())

        existing.rmdir()
        self.link.rmdir()
        alias = self.repo / 'alias'
        alias.symlink_to(self.shared, target_is_directory=True)
        self.make_link('../alias')
        self.assertIn('冲突', self.run_cli('list').stdout)
        self.run_cli('add', 'claude-code', '--apply', expected=2)
        self.run_cli('remove', 'claude-code', '--apply', expected=2)
        self.assertEqual(os.readlink(self.link), '../alias')
        self.assertFalse(self.shared.exists())

    def test_symlinked_parents_are_conflicts_and_are_not_traversed(self):
        outside = self.base / 'outside'
        outside.mkdir()
        for parent in (self.link.parent, self.shared.parent):
            with self.subTest(parent=parent):
                parent.symlink_to(outside, target_is_directory=True)
                self.assertIn('冲突', self.run_cli('list').stdout)
                self.run_cli('add', 'claude-code', '--apply', expected=2)
                self.run_cli('remove', 'claude-code', '--apply', expected=2)
                self.assertEqual(list(outside.iterdir()), [])
                self.assertEqual(list(self.repo.iterdir()), [parent])
                parent.unlink()

    def test_invalid_shared_directory_is_a_conflict(self):
        self.shared.parent.mkdir()
        outside = self.base / 'outside'
        outside.mkdir()
        for as_link in (False, True):
            with self.subTest(as_link=as_link):
                if as_link:
                    self.shared.symlink_to(outside, target_is_directory=True)
                else:
                    self.shared.write_text('existing', encoding='utf-8')
                self.assertIn('冲突', self.run_cli('list').stdout)
                self.run_cli('add', 'claude-code', '--apply', expected=2)
                self.assertFalse(self.link.parent.exists())
                if as_link:
                    self.assertEqual(self.shared.readlink(), outside)
                else:
                    self.assertEqual(self.shared.read_text(encoding='utf-8'), 'existing')
                self.shared.unlink()

    def test_native_agents_leave_filesystem_untouched(self):
        for agent in ('codex', 'antigravity'):
            with self.subTest(agent=agent):
                self.assertIn('直接读取 .agents/skills', self.run_cli('add', agent).stdout)
                self.assertIn('links add', self.run_cli('add', agent, '--apply').stdout)
                self.assertIn('仍会直接读取', self.run_cli('remove', agent, '--apply').stdout)
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_repo_defaults_to_git_root_from_subdirectory(self):
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True, capture_output=True)
        nested = self.repo / 'src' / 'nested'
        nested.mkdir(parents=True)
        self.run_cli('add', 'claude-code', '--apply', cwd=nested, explicit_repo=False)
        self.assertEqual(os.readlink(self.link), '../.agents/skills')
        self.assertFalse((nested / '.claude').exists())
        result = self.run_cli('list', expected=2, explicit_repo=False)
        self.assertIn('--repo PATH', result.stderr)

    def test_failed_link_creation_cleans_only_new_directories(self):
        self.link.parent.mkdir()
        plan = cli.plan_claude_link(self.repo, 'add')
        with patch.object(Path, 'symlink_to', side_effect=PermissionError('injected failure')):
            with self.assertRaisesRegex(cli.ApplyError, 'injected failure'):
                cli.apply_claude_link(self.repo, 'add', *plan)
        self.assertEqual(list(self.repo.iterdir()), [self.link.parent])
        self.assertFalse(self.link.is_symlink())

    def test_failed_cleanup_reports_paths_and_preserves_new_contents(self):
        plan = cli.plan_claude_link(self.repo, 'add')
        added_file = self.shared / 'local-skill'

        def fail_link_creation(*args, **kwargs):
            added_file.write_text('existing', encoding='utf-8')
            raise OSError('injected failure')

        with patch.object(Path, 'symlink_to', side_effect=fail_link_creation):
            with self.assertRaises(cli.ApplyError) as raised:
                cli.apply_claude_link(self.repo, 'add', *plan)
        self.assertIn('恢复未完成', str(raised.exception))
        self.assertIn(str(self.shared), str(raised.exception))
        self.assertEqual(added_file.read_text(encoding='utf-8'), 'existing')
        self.assertFalse(self.link.parent.exists())

    def test_failed_cleanup_preserves_replacement_empty_directory(self):
        plan = cli.plan_claude_link(self.repo, 'add')
        original = self.base / 'original-skills'

        def replace_directory_and_fail(*args, **kwargs):
            self.shared.rename(original)
            self.shared.mkdir()
            raise OSError('injected failure')

        with patch.object(Path, 'symlink_to', side_effect=replace_directory_and_fail):
            with self.assertRaisesRegex(cli.ApplyError, '目录已被替换'):
                cli.apply_claude_link(self.repo, 'add', *plan)
        self.assertEqual(list(self.shared.iterdir()), [])
        self.assertTrue(original.is_dir())
        self.assertFalse(self.link.parent.exists())


if __name__ == '__main__':
    unittest.main()
