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

    def test_periodic_watcher_uses_interval_and_stops_cleanly(self):
        directory = self.project / ".recovery"
        directory.mkdir()
        (directory / "config.json").write_text(json.dumps({"periodic_enabled": True, "periodic_interval_seconds": 30}))
        process = subprocess.Popen(
            [sys.executable, str(REPOSITORY / "bin/recovery"), "watch", "--interval", "30"],
            cwd=self.project, env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.addCleanup(lambda: process.poll() is None and process.terminate())
        self.assertIn("Periodic snapshots every 30s", process.stdout.readline())
        process.send_signal(2)
        output, error = process.communicate(timeout=5)
        self.assertEqual(process.returncode, 0, output + error)
        self.assertIn("Periodic snapshots stopped", output)
        self.assertEqual(error, "")

    def test_watcher_rejects_zero_interval(self):
        result = self.run_cli("watch", "--interval", "0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("at least 30 seconds", result.stderr)

    def test_watcher_requires_enabled_periodic_setting(self):
        result = self.run_cli("watch")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Enable periodic snapshots", result.stderr)

    def test_periodic_config_can_be_enabled_and_disabled(self):
        enabled = self.run_cli("config", "--periodic", "true", "--interval", "30")
        self.assertEqual(enabled.returncode, 0, enabled.stderr)
        settings = json.loads((self.project / ".recovery/config.json").read_text())
        self.assertTrue(settings["periodic_enabled"])
        self.assertEqual(settings["periodic_interval_seconds"], 30)
        status = self.run_cli("status")
        self.assertIn("Periodic scheduling: enabled", status.stdout)
        disabled = self.run_cli("config", "--periodic", "false")
        self.assertEqual(disabled.returncode, 0, disabled.stderr)
        settings = json.loads((self.project / ".recovery/config.json").read_text())
        self.assertFalse(settings["periodic_enabled"])

    def test_legacy_periodic_flag_is_reported_as_enabled(self):
        directory = self.project / ".recovery"
        directory.mkdir()
        (directory / "config.json").write_text(json.dumps({"periodic_enabled": True}))
        result = self.run_cli("status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Periodic scheduling: enabled", result.stdout)
        result = self.run_cli("config", "--periodic", "false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads((directory / "config.json").read_text())["periodic_enabled"])


if __name__ == "__main__":
    unittest.main()
