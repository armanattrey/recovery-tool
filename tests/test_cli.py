import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.environment = dict(os.environ, HOME=str(self.home))

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, str(REPOSITORY / "bin/recovery"), *arguments],
            cwd=self.project, env=self.environment, capture_output=True, text=True,
        )

    def test_list_steps_match_restore_steps(self):
        document = self.project / "file.txt"
        document.write_text("first")
        self.assertEqual(self.run_cli("save", "first").returncode, 0)
        document.write_text("second")
        self.assertEqual(self.run_cli("save", "second").returncode, 0)
        listing = self.run_cli("list")
        self.assertEqual(listing.returncode, 0)
        rows = [line for line in listing.stdout.splitlines() if line.startswith("[HEAD~")]
        self.assertIn("[HEAD~1]", rows[0])
        self.assertIn("second", rows[0])
        self.assertIn("[HEAD~2]", rows[1])
        result = self.run_cli("restore", "HEAD~2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Safety backup ID: cp_", result.stdout)
        self.assertEqual(document.read_text(), "first")

    def test_bad_config_returns_clear_failure(self):
        directory = self.project / ".recovery"
        directory.mkdir()
        (directory / "config.json").write_text("{broken")
        result = self.run_cli("save")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cannot read recovery configuration", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unimplemented_periodic_scheduling_is_rejected(self):
        result = self.run_cli("config", "--periodic", "true")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Periodic scheduling is unavailable", result.stderr)
        self.assertFalse((self.project / ".recovery/config.json").exists())

    def test_legacy_periodic_flag_is_reported_as_unavailable(self):
        directory = self.project / ".recovery"
        directory.mkdir()
        (directory / "config.json").write_text(json.dumps({"periodic_enabled": True}))
        result = self.run_cli("status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Periodic scheduling: unavailable", result.stdout)
        result = self.run_cli("config", "--periodic", "false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads((directory / "config.json").read_text())["periodic_enabled"])


if __name__ == "__main__":
    unittest.main()
