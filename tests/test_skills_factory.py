"""Behavior and recovery tests; all --apply operations use temporary repositories."""

from __future__ import annotations

import importlib.util
import io
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "skills_factory.py"
SPEC = importlib.util.spec_from_file_location("skills_factory", SCRIPT)
sync = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = sync
SPEC.loader.exec_module(sync)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        for directory in ("workbench", "skills", "scripts"):
            (self.root / directory).mkdir()
        shutil.copy2(SCRIPT, self.root / "scripts" / SCRIPT.name)
        self.cwd = Path(self.temp.name) / "elsewhere"
        self.cwd.mkdir()
        self.addCleanup(self.make_writable)

    def make_writable(self):
        for current, _dirs, _files in os.walk(self.root):
            Path(current).chmod(0o700)

    def package(self, name="alpha", workspace=None, description="A test skill"):
        path = self.root / "workbench" / (workspace or name) / "drafts" / name
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {description}\n---\n# Test\n", encoding="utf-8"
        )
        return path

    def target(self, name="alpha"):
        path = self.root / "skills" / name
        path.mkdir()
        (path / "old.txt").write_text("old", encoding="utf-8")
        return path

    def run_cli(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, str(self.root / "scripts" / SCRIPT.name), *args],
            cwd=self.cwd, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def state(self):
        """Include file timestamps to detect writes, not directory access times."""
        entries = {}
        for path in sorted(self.root.rglob("*")):
            relative = path.relative_to(self.root).as_posix()
            info = path.lstat()
            if path.is_symlink():
                data = os.readlink(path)
            elif path.is_file():
                data = (path.read_bytes(), info.st_mtime_ns, info.st_ino)
            else:
                data = None
            entries[relative] = (stat.S_IMODE(info.st_mode), data)
        return entries

    def plans(self, *names):
        return sync.build_plans(self.root, list(names), False)

    def assert_no_transactions(self):
        self.assertEqual(list(self.root.glob(".skills-factory-sync-*")), [])

    def test_preview_is_read_only_and_works_from_other_cwd(self):
        source = self.package()
        (source / "new.txt").write_text("new")
        self.target()
        before = self.state()
        result = self.run_cli("sync", "alpha")
        self.assertIn('新增 "skills/alpha/new.txt"', result.stdout)
        self.assertIn('删除 "skills/alpha/old.txt"', result.stdout)
        self.assertIn("仅预览", result.stdout)
        self.assertEqual(self.state(), before)
        self.assert_no_transactions()

    def test_apply_mirrors_selected_package_and_keeps_other_targets(self):
        source = self.package()
        (source / "new.txt").write_text("new")
        (source.parent.parent / "BRIEF.md").write_text("not published")
        target = self.target()
        other = self.target("unmanaged")
        agents = self.root / ".agents" / "skills" / "alpha"
        agents.mkdir(parents=True)
        (agents / "keep").write_text("agent copy")
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual(sync.inventory(source, filtered=True), sync.inventory(target))
        self.assertFalse((target / "old.txt").exists())
        self.assertFalse((target / "BRIEF.md").exists())
        self.assertEqual((other / "old.txt").read_text(), "old")
        self.assertEqual((agents / "keep").read_text(), "agent copy")
        self.assert_no_transactions()

    def test_multiple_packages_in_one_workspace(self):
        self.package("alpha", "shared")
        self.package("beta", "shared")
        self.run_cli("sync", "beta", "alpha", "alpha", "--apply")
        self.assertEqual(len(list((self.root / "skills").iterdir())), 2)

    def test_all_discovers_only_standard_packages(self):
        self.package("alpha")
        self.package("beta")
        self.package("template", "_template")
        historical = self.root / "workbench" / "historical"
        historical.mkdir()
        (historical / "SKILL.md").write_text("old material")
        (historical / "v9.md").write_text("latest is not a release")
        self.run_cli("sync", "--all", "--apply")
        self.assertEqual({p.name for p in (self.root / "skills").iterdir()}, {"alpha", "beta"})

    def test_no_packages_is_successful_noop(self):
        self.run_cli("sync", "--all", "--apply")
        self.assert_no_transactions()

    def test_invalid_selection_does_not_write(self):
        self.package()
        before = self.state()
        for args in (("sync",), ("sync", "--all", "alpha"), ("sync", "../alpha"),
                     ("sync", "missing", "--apply"), ("sync", "alpha", "missing", "--apply")):
            with self.subTest(args=args):
                self.run_cli(*args, expected=2)
                self.assertEqual(self.state(), before)

    def test_duplicate_global_identity_is_error_even_for_explicit_selection(self):
        self.package("alpha", "one")
        self.package("alpha", "two")
        result = self.run_cli("sync", "alpha", "--apply", expected=2)
        self.assertIn("冲突", result.stderr)
        self.assertFalse((self.root / "skills" / "alpha").exists())

    def test_invalid_selected_metadata_blocks_entire_batch(self):
        self.package("alpha")
        bad = self.package("beta")
        (bad / "SKILL.md").write_text("---\nname: wrong\ndescription: text\n---\n")
        self.run_cli("sync", "alpha", "beta", "--apply", expected=2)
        self.assertEqual(list((self.root / "skills").iterdir()), [])

    def test_unselected_invalid_metadata_does_not_block_selected_skill(self):
        self.package("alpha")
        self.package("beta", description="null")
        self.run_cli("sync", "alpha", "--apply")
        self.assertFalse((self.root / "skills" / "beta").exists())
        self.run_cli("sync", "--all", expected=2)

    def test_metadata_validation(self):
        source = self.package()
        invalid = [
            "no frontmatter", "---\nname: alpha\ndescription: x\n",
            "---\nname: alpha\n---", "---\nname: alpha\ndescription: ''\n---",
            "---\nname: alpha\ndescription: null\n---",
            "---\nname: alpha\ndescription: []\n---",
            "---\nname: alpha\ndescription: true\n---",
            "---\nname: alpha\ndescription: 1e3\n---",
            "---\nname: alpha\ndescription: 0x12\n---",
            "---\nname: alpha\ndescription: .Inf\n---",
            "---\nname: alpha\ndescription: &anchor text\n---",
            "---\nname: alpha\nname: alpha\ndescription: text\n---",
            "---\nname: alpha\ndescription: >\nmetadata:\n  version: 1\n---",
        ]
        for text in invalid:
            with self.subTest(text=text):
                (source / "SKILL.md").write_text(text)
                self.run_cli("sync", "alpha", expected=2)
        (source / "SKILL.md").write_bytes(b"---\nname: alpha\ndescription: \xff\n---")
        self.run_cli("sync", "alpha", expected=2)

    def test_common_metadata_string_formats(self):
        source = self.package()
        for description in ('plain text # comment', '"quoted: text" # comment',
                            "'it''s a skill'", '>\n  folded text\n  continued',
                            '|-\n  literal text', '>+ # comment\n  text'):
            with self.subTest(description=description):
                (source / "SKILL.md").write_text(
                    f'---\nname: "alpha"\ndescription: {description}\nmetadata:\n  version: 1\n---'
                )
                self.run_cli("sync", "alpha")

    def test_metadata_other_fields_are_not_required(self):
        self.package()
        self.run_cli("sync", "alpha", "--apply")

    def test_missing_skill_file_not_discovered(self):
        source = self.package()
        (source / "SKILL.md").unlink()
        self.run_cli("sync", "alpha", expected=2)
        self.run_cli("sync", "--all")

    def test_skill_md_must_be_regular_file(self):
        source = self.package()
        (source / "SKILL.md").unlink()
        (source / "SKILL.md").mkdir()
        self.run_cli("sync", "alpha", expected=2)

    def test_filtering_hidden_files_and_target_cleanup(self):
        source = self.package()
        (source / ".config").write_text("keep hidden file")
        (source / "empty").mkdir()
        for base in (source, self.target()):
            for dirname in (".git", "nested/__pycache__"):
                (base / dirname).mkdir(parents=True)
                (base / dirname / "junk").write_text("ignored")
            for filename in (".DS_Store", "cache.pyc", "cache.pyo"):
                (base / filename).write_text("ignored")
        result = self.run_cli("sync", "alpha", "--apply")
        target = self.root / "skills" / "alpha"
        self.assertTrue((target / ".config").exists())
        self.assertTrue((target / "empty").is_dir())
        self.assertFalse((target / "nested" / "__pycache__").exists())
        self.assertFalse((target / ".git").exists())
        self.assertIn(".DS_Store", result.stdout)
        self.assertEqual(sync.inventory(source, filtered=True), sync.inventory(target))

    def test_content_and_permissions_compared_not_only_timestamp(self):
        source = self.package()
        target = self.root / "skills" / "alpha"
        (source / "run.py").write_text("old")
        (source / "run.py").chmod(0o644)
        self.run_cli("sync", "alpha", "--apply")
        timestamp = (target / "run.py").stat().st_mtime_ns
        (source / "run.py").write_text("new")
        os.utime(source / "run.py", ns=(timestamp, timestamp))
        (source / "run.py").chmod(0o755)
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual((target / "run.py").read_text(), "new")
        self.assertEqual(stat.S_IMODE((target / "run.py").stat().st_mode), 0o755)

    def test_permission_only_change_is_applied(self):
        source = self.package()
        self.run_cli("sync", "alpha", "--apply")
        (source / "SKILL.md").chmod(0o755)
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual(stat.S_IMODE((self.root / "skills/alpha/SKILL.md").stat().st_mode), 0o755)

    def test_unchanged_files_not_rewritten_and_noop_does_not_stage(self):
        source = self.package()
        (source / "change").write_text("before")
        self.run_cli("sync", "alpha", "--apply")
        target = self.root / "skills" / "alpha" / "SKILL.md"
        before = target.stat()
        (source / "change").write_text("after")
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual(target.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(target.stat().st_ino, before.st_ino)
        plans = self.plans("alpha")
        with patch.object(sync.tempfile, "mkdtemp", side_effect=AssertionError("no staging")):
            sync.apply_plans(self.root, plans)
        self.assertIn("无变更", self.run_cli("sync", "alpha").stdout)

    def test_file_directory_replacements_and_empty_directory_removal(self):
        source = self.package()
        target = self.target()
        (source / "was-file").mkdir()
        (source / "was-file" / "child").write_text("new")
        (source / "was-dir").write_text("now a file")
        (target / "was-file").write_text("old")
        (target / "was-dir").mkdir()
        (target / "was-dir" / "old").write_text("old")
        (target / "old-empty").mkdir()
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual(sync.inventory(source, filtered=True), sync.inventory(target))

    def test_read_only_source_directories(self):
        source = self.package()
        (source / "dir").mkdir()
        (source / "dir" / "file").write_text("data")
        (source / "dir").chmod(0o555)
        source.chmod(0o555)
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual(sync.inventory(source), sync.inventory(self.root / "skills/alpha"))
        self.assert_no_transactions()

    def test_read_only_existing_target_directory_can_be_updated(self):
        source = self.package()
        self.run_cli("sync", "alpha", "--apply")
        target = self.root / "skills/alpha"
        (source / "dir").mkdir()
        (source / "dir/file").write_text("new")
        target.chmod(0o555)
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual(sync.inventory(source), sync.inventory(target))

    def test_symbolic_links_rejected_in_source_and_target(self):
        source = self.package()
        outside = self.cwd / "outside"
        outside.write_text("do not touch")
        for base in (source, self.target()):
            link = base / "link"
            link.symlink_to(outside)
            self.run_cli("sync", "alpha", "--apply", expected=2)
            self.assertEqual(outside.read_text(), "do not touch")
            link.unlink()

    def test_dangling_links_rejected_even_when_ignored(self):
        source = self.package()
        (source / "__pycache__").mkdir()
        (source / "__pycache__/bad").symlink_to(self.cwd / "missing")
        self.run_cli("sync", "alpha", "--apply", expected=2)

    def test_skill_md_link_rejected_without_reading_link_target(self):
        source = self.package()
        (source / "SKILL.md").unlink()
        (source / "SKILL.md").symlink_to(self.cwd / "missing")
        self.run_cli("sync", "alpha", "--apply", expected=2)

    def test_discovery_path_links_rejected(self):
        for level in ("workbench", "workspace", "drafts", "package", "skills", "target"):
            with self.subTest(level=level):
                # Each subtest has a separate temporary repo under this test's root.
                base = self.root / level
                (base / "workbench/ws/drafts/alpha").mkdir(parents=True)
                (base / "skills").mkdir()
                package = base / "workbench/ws/drafts/alpha"
                (package / "SKILL.md").write_text("---\nname: alpha\ndescription: test\n---")
                if level == "target":
                    path = base / "skills/alpha"
                    path.symlink_to(self.cwd, target_is_directory=True)
                else:
                    path = {"workbench": base / "workbench", "workspace": base / "workbench/ws",
                            "drafts": package.parent, "package": package,
                            "skills": base / "skills"}[level]
                    moved = base / "moved"
                    path.rename(moved)
                    path.symlink_to(moved, target_is_directory=True)
                with self.assertRaises(sync.SyncError):
                    sync.build_plans(base, ["alpha"], False)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires FIFO support")
    def test_special_files_rejected(self):
        source = self.package()
        os.mkfifo(source / "fifo")
        self.run_cli("sync", "alpha", "--apply", expected=2)
        (source / "fifo").unlink()
        target = self.target()
        os.mkfifo(target / "fifo")
        self.run_cli("sync", "alpha", "--apply", expected=2)

    def test_existing_target_regular_file_rejected(self):
        self.package()
        (self.root / "skills/alpha").write_text("not a directory")
        self.run_cli("sync", "alpha", "--apply", expected=2)

    def test_prepare_failure_does_not_touch_delivery(self):
        self.package()
        self.target()
        before = sync.inventory(self.root / "skills/alpha")
        with patch.object(sync.shutil, "copy2", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                sync.apply_plans(self.root, self.plans("alpha"))
        self.assertEqual(sync.inventory(self.root / "skills/alpha"), before)
        self.assert_no_transactions()

    def test_rollback_all_touched_targets_including_new_targets(self):
        self.package("alpha")
        self.package("beta")
        alpha = self.target("alpha")
        before = sync.inventory(alpha)
        real_apply = sync.apply_one

        def fail_second(plan, staged):
            real_apply(plan, staged)
            if plan.name == "beta":
                raise OSError("injected write failure")

        with patch.object(sync, "apply_one", side_effect=fail_second):
            with self.assertRaisesRegex(sync.ApplyError, "已回滚"):
                sync.apply_plans(self.root, self.plans("alpha", "beta"))
        self.assertEqual(sync.inventory(alpha), before)
        self.assertFalse((self.root / "skills/beta").exists())
        self.assert_no_transactions()

    def test_restore_failure_preserves_backup_and_reports_paths(self):
        self.package()
        self.target()
        with patch.object(sync, "apply_one", side_effect=OSError("write failed")):
            with patch.object(sync, "restore_one", side_effect=OSError("restore failed")):
                with self.assertRaises(sync.ApplyError) as raised:
                    sync.apply_plans(self.root, self.plans("alpha"))
        transactions = list(self.root.glob(".skills-factory-sync-*"))
        self.assertEqual(len(transactions), 1)
        self.assertEqual((transactions[0] / "backup-0/old.txt").read_text(), "old")
        self.assertIn(str(self.root / "skills/alpha"), str(raised.exception))
        self.assertIn(str(transactions[0]), str(raised.exception))

    def test_failed_new_target_restore_does_not_lose_other_backups(self):
        self.package("alpha")
        self.package("beta")
        self.target("alpha")
        real_restore = sync.restore_one
        real_apply = sync.apply_one

        def fail_second(plan, staged):
            real_apply(plan, staged)
            if plan.name == "beta":
                raise OSError("write failed")

        def fail_restore_beta(plan, backup):
            if plan.name == "beta":
                raise OSError("cannot remove new target")
            real_restore(plan, backup)

        with patch.object(sync, "apply_one", side_effect=fail_second):
            with patch.object(sync, "restore_one", side_effect=fail_restore_beta):
                with self.assertRaises(sync.ApplyError):
                    sync.apply_plans(self.root, self.plans("alpha", "beta"))
        self.assertEqual((self.root / "skills/alpha/old.txt").read_text(), "old")
        self.assertEqual(len(list(self.root.glob(".skills-factory-sync-*"))), 1)

    def test_source_changed_during_staging_is_detected(self):
        self.package()
        plans = self.plans("alpha")
        real_copy = sync.copy_snapshot

        def changed_copy(source, destination, entries):
            real_copy(source, destination, entries)
            (destination / "SKILL.md").write_text("changed while copying")

        with patch.object(sync, "copy_snapshot", side_effect=changed_copy):
            with self.assertRaises(sync.SyncError):
                sync.apply_plans(self.root, plans)
        self.assertFalse((self.root / "skills/alpha").exists())
        self.assert_no_transactions()

    def test_target_changed_after_plan_is_not_overwritten(self):
        self.package()
        target = self.target()
        plans = self.plans("alpha")
        (target / "old.txt").write_text("external change")
        with self.assertRaises(sync.SyncError):
            sync.apply_plans(self.root, plans)
        self.assertEqual((target / "old.txt").read_text(), "external change")
        self.assert_no_transactions()

    def test_io_errors_exit_one(self):
        self.package()
        with patch.object(sync, "build_plans", side_effect=OSError("read failed")):
            with patch.object(sys, "stderr", io.StringIO()) as errors:
                self.assertEqual(sync.main(["sync", "alpha"]), 1)
            self.assertIn("read failed", errors.getvalue())

    def test_all_backups_prepared_before_first_delivery_write(self):
        self.package("alpha")
        self.package("beta")
        alpha = self.target("alpha")
        beta = self.target("beta")
        before = (sync.inventory(alpha), sync.inventory(beta))
        real_copy = sync.copy_snapshot

        def fail_last_backup(source, destination, entries):
            if destination.name == "backup-1":
                raise OSError("backup storage unavailable")
            real_copy(source, destination, entries)

        with patch.object(sync, "copy_snapshot", side_effect=fail_last_backup):
            with patch.object(sync, "apply_one", side_effect=AssertionError("must not write")):
                with self.assertRaises(OSError):
                    sync.apply_plans(self.root, self.plans("alpha", "beta"))
        self.assertEqual((sync.inventory(alpha), sync.inventory(beta)), before)
        self.assert_no_transactions()

    def test_real_file_replace_failure_rolls_back_partial_changes(self):
        source = self.package()
        (source / "a.txt").write_text("new")
        target = self.target()
        before = sync.inventory(target)
        real_replace = sync.os.replace

        def fail_skill_file(source_path, target_path):
            if Path(target_path).name == "SKILL.md":
                raise OSError("replace denied")
            return real_replace(source_path, target_path)

        with patch.object(sync.os, "replace", side_effect=fail_skill_file):
            with self.assertRaisesRegex(sync.ApplyError, "已回滚"):
                sync.apply_plans(self.root, self.plans("alpha"))
        self.assertEqual(sync.inventory(target), before)
        self.assert_no_transactions()

    def test_keyboard_interrupt_during_write_preserves_recovery_data(self):
        self.package()
        self.target()
        with patch.object(sync, "apply_one", side_effect=KeyboardInterrupt):
            with self.assertRaisesRegex(sync.ApplyError, "操作中断"):
                sync.apply_plans(self.root, self.plans("alpha"))
        transaction, = self.root.glob(".skills-factory-sync-*")
        self.assertEqual((transaction / "backup-0/old.txt").read_text(), "old")

    def test_keyboard_interrupt_during_restore_preserves_recovery_data(self):
        self.package()
        self.target()
        with patch.object(sync, "apply_one", side_effect=OSError("write failed")):
            with patch.object(sync, "restore_one", side_effect=KeyboardInterrupt):
                with self.assertRaisesRegex(sync.ApplyError, "操作中断"):
                    sync.apply_plans(self.root, self.plans("alpha"))
        transaction, = self.root.glob(".skills-factory-sync-*")
        self.assertEqual((transaction / "backup-0/old.txt").read_text(), "old")

    def test_incoming_external_symlink_still_points_to_updated_target(self):
        source = self.package()
        self.run_cli("sync", "alpha", "--apply")
        incoming = self.cwd / "installed-alpha"
        incoming.symlink_to(self.root / "skills/alpha", target_is_directory=True)
        (source / "new.txt").write_text("new content")
        self.run_cli("sync", "alpha", "--apply")
        self.assertEqual((incoming / "new.txt").read_text(), "new content")
        self.assertTrue(incoming.is_symlink())

    def test_permission_preserving_rollback_for_readonly_target(self):
        source = self.package()
        target = self.target()
        target.chmod(0o555)
        before = sync.inventory(target)
        real_apply = sync.apply_one

        def fail_after_write(plan, staged):
            real_apply(plan, staged)
            raise OSError("after write")

        with patch.object(sync, "apply_one", side_effect=fail_after_write):
            with self.assertRaises(sync.ApplyError):
                sync.apply_plans(self.root, self.plans("alpha"))
        self.assertEqual(sync.inventory(target), before)
        self.assert_no_transactions()

    def test_control_characters_in_filenames_are_escaped_in_preview(self):
        source = self.package()
        (source / "line\nbreak").write_text("data")
        result = self.run_cli("sync", "alpha")
        self.assertIn('line\\nbreak', result.stdout)
        self.assertNotIn('line\nbreak', result.stdout)


if __name__ == "__main__":
    unittest.main()
