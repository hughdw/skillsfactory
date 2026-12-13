from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1] / "drafts" / "prepare-skill-workbench"


class PrepareWorkbenchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        temp_root = Path(self.temporary_directory.name)
        installed_package = temp_root / "installed-skills" / PACKAGE.name
        shutil.copytree(PACKAGE, installed_package)
        self.script = installed_package / "scripts" / "prepare_workbench.py"

        self.repo_root = temp_root / "repository"
        self.repo_root.mkdir()
        (self.repo_root / "workbench").mkdir()

    def run_script(self, name: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(self.script),
                "--repo-root",
                str(self.repo_root),
                "--name",
                name,
            ],
            cwd=self.repo_root,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_creates_workbench_from_bundled_template(self) -> None:
        result = self.run_script("sample-skill")

        self.assertEqual(result.returncode, 0, result.stderr)
        destination = self.repo_root / "workbench" / "sample-skill"
        self.assertTrue(destination.is_dir())
        for filename in ("AGENTS.md", "BRIEF.md"):
            text = (destination / filename).read_text(encoding="utf-8")
            self.assertIn("sample-skill", text)
            self.assertNotIn("<skill-name>", text)
        for dirname in ("drafts", "fixtures", "notes", "references"):
            self.assertEqual(
                sorted(path.name for path in (destination / dirname).iterdir()),
                [".gitkeep"],
            )

    def test_missing_workbench_fails_without_writing(self) -> None:
        (self.repo_root / "workbench").rmdir()

        result = self.run_script("sample-skill")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("workbench directory does not exist", result.stderr)
        self.assertEqual(list(self.repo_root.iterdir()), [])

    def test_rejects_invalid_name_without_writing(self) -> None:
        result = self.run_script("Invalid_Name")

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.repo_root / "workbench" / "Invalid_Name").exists())

    def test_preserves_existing_destination(self) -> None:
        destination = self.repo_root / "workbench" / "sample-skill"
        destination.mkdir()
        marker = destination / "keep.txt"
        marker.write_text("unchanged", encoding="utf-8")

        result = self.run_script("sample-skill")

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_does_not_modify_derived_skill_directories(self) -> None:
        derived_directories = (
            self.repo_root / "skills" / "sample-skill",
            self.repo_root / ".agents" / "skills" / "sample-skill",
        )
        for directory in derived_directories:
            directory.mkdir(parents=True)
            (directory / "SKILL.md").write_text("derived copy\n", encoding="utf-8")

        result = self.run_script("sample-skill")

        self.assertEqual(result.returncode, 0, result.stderr)
        for directory in derived_directories:
            self.assertEqual(
                (directory / "SKILL.md").read_text(encoding="utf-8"),
                "derived copy\n",
            )


if __name__ == "__main__":
    unittest.main()
