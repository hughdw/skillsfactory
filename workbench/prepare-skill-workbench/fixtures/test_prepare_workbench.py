from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "drafts"
    / "prepare-skill-workbench"
    / "scripts"
    / "prepare_workbench.py"
)


class PrepareWorkbenchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.repo_root = Path(self.temporary_directory.name)
        (self.repo_root / "README.md").write_text("# Test repository\n", encoding="utf-8")
        (self.repo_root / "skills").mkdir()
        (self.repo_root / "workbench").mkdir()
        (self.repo_root / "workbench" / "README.md").write_text(
            "# Workbench\n", encoding="utf-8"
        )
        template = self.repo_root / "workbench" / "_template"
        template.mkdir()
        (template / "AGENTS.md").write_text(
            "Only create <skill-name>.\n", encoding="utf-8"
        )
        (template / "BRIEF.md").write_text(
            "# <skill-name> brief\n", encoding="utf-8"
        )
        for dirname in ("drafts", "fixtures", "notes", "references"):
            (template / dirname).mkdir()
            (template / dirname / ".gitkeep").touch()

    def run_script(self, name: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--repo-root",
                str(self.repo_root),
                "--name",
                name,
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_creates_workbench_and_replaces_placeholders(self) -> None:
        result = self.run_script("sample-skill")

        self.assertEqual(result.returncode, 0, result.stderr)
        destination = self.repo_root / "workbench" / "sample-skill"
        self.assertTrue(destination.is_dir())
        for filename in ("AGENTS.md", "BRIEF.md"):
            text = (destination / filename).read_text(encoding="utf-8")
            self.assertIn("sample-skill", text)
            self.assertNotIn("<skill-name>", text)
        for dirname in ("drafts", "fixtures", "notes", "references"):
            self.assertTrue((destination / dirname).is_dir())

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
