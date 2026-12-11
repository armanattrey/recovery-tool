import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="recovery install ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.home = self.root / "user's home"
        self.home.mkdir()
        self.project = self.root / "project"
        self.project.mkdir()
        self.environment = dict(os.environ, HOME=str(self.home))
        self.environment.pop("PYTHONPATH", None)

    def install(self, *arguments, check=True):
        return subprocess.run(
            ["bash", str(REPOSITORY / "install.sh"), *arguments],
            cwd=self.project, env=self.environment, check=check,
            capture_output=True, text=True,
        )

    def cli(self, *arguments):
        return subprocess.run(
            [str(self.home / ".local/bin/recovery"), *arguments],
            cwd=self.project, env=self.environment, check=True,
            capture_output=True, text=True,
        ).stdout

    def test_claude_only_save_restore_and_project_override(self):
        self.install("--target", "claude", "--manual")
        self.assertFalse((self.home / ".codex").exists())
        self.assertFalse((self.home / ".gemini").exists())
        self.assertFalse((self.project / ".cursor").exists())
        for relative in (
            ".claude/commands/checkpoint.md",
            ".claude/commands/rollback.md",
            ".claude/skills/recovery/SKILL.md",
            ".claude/plugins/recovery-tool/.claude-plugin/plugin.json",
        ):
            self.assertTrue((self.home / relative).is_file())
        self.assertIn("MANUAL", self.cli("status"))
        document = self.project / "example.txt"
        document.write_text("original")
        (self.project / ".env").write_text("scratch secret")
        self.cli("save", "baseline")
        document.write_text("changed")
        self.cli("restore", "1")
        self.assertEqual(document.read_text(), "original")
        self.assertEqual((self.project / ".env").read_text(), "scratch secret")
        self.assertEqual(list((self.project / ".recovery/snapshots").rglob(".env")), [])
        self.cli("config", "--mode", "auto")
        self.assertIn("AUTO", self.cli("status"))
        config = json.loads((self.home / ".recovery/config.json").read_text())
        self.assertEqual(config["mode"], "manual")

    def test_codex_reinstall_preserves_instructions_and_settings(self):
        instructions = self.home / ".codex/AGENTS.md"
        instructions.parent.mkdir()
        instructions.write_text("Personal instructions\n")
        config = self.home / ".recovery/config.json"
        config.parent.mkdir()
        config.write_text(json.dumps({"max_checkpoints": 17, "ignored_patterns": [".recovery", "custom"]}))
        self.install("--manual", "--target", "codex")
        first = instructions.read_text()
        self.install("--auto", "--target", "codex")
        self.assertEqual(instructions.read_text(), first)
        self.assertTrue(first.startswith("Personal instructions\n"))
        self.assertEqual(first.count("<!-- recovery-tool:start -->"), 1)
        settings = json.loads(config.read_text())
        self.assertEqual(settings["max_checkpoints"], 17)
        self.assertEqual(settings["ignored_patterns"], [".recovery", "custom"])
        self.assertEqual(settings["mode"], "auto")

    def test_invalid_arguments_do_not_install(self):
        for arguments in (("--target",), ("--target", "unknown"), ("--unknown",)):
            result = self.install(*arguments, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(list(self.home.iterdir()), [])

    def test_installed_cli_survives_source_removal(self):
        source = self.root / "source checkout"
        shutil.copytree(REPOSITORY, source, ignore=shutil.ignore_patterns(".git", ".recovery", "__pycache__"))
        subprocess.run(
            ["bash", str(source / "install.sh"), "--manual", "--target", "claude"],
            cwd=self.project, env=self.environment, check=True, capture_output=True,
        )
        shutil.rmtree(source)
        self.assertIn("MANUAL", self.cli("status"))

    def test_malformed_codex_markers_preserve_file(self):
        instructions = self.home / ".codex/AGENTS.md"
        instructions.parent.mkdir()
        original = "Personal instructions\n<!-- recovery-tool:start -->\n"
        instructions.write_text(original)
        result = self.install("--manual", "--target", "codex", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(instructions.read_text(), original)


if __name__ == "__main__":
    unittest.main()
