import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.config import load_config, save_config, validate_config, write_json


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.project = self.root / "project"
        self.project.mkdir()
        environment = patch.dict(os.environ, {"HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    def test_project_overrides_global_and_storage_is_always_ignored(self):
        (self.home / ".recovery").mkdir()
        (self.home / ".recovery/config.json").write_text(json.dumps({"mode": "manual", "max_checkpoints": 5}))
        save_config({"mode": "auto", "ignored_patterns": []}, self.project)
        config = load_config(self.project)
        self.assertEqual(config["mode"], "auto")
        self.assertIn(".git", config["ignored_patterns"])
        self.assertIn(".recovery", config["ignored_patterns"])

    def test_corrupt_configuration_fails_closed(self):
        directory = self.project / ".recovery"
        directory.mkdir()
        config = directory / "config.json"
        for content in ("{broken", "[]", '{"max_checkpoints": 0}', '{"ignored_patterns": "*"}'):
            config.write_text(content)
            with self.assertRaises(ValueError):
                load_config(self.project)
            self.assertEqual(config.read_text(), content)

    def test_invalid_types_rejected(self):
        for settings in ({"mode": "invalid"}, {"max_checkpoints": True}, {"auto_before_edits": "false"},
                         {"periodic_enabled": 1}, {"periodic_interval_seconds": -1}, {"ignored_patterns": [1]}):
            with self.assertRaises(ValueError):
                validate_config(settings)

    def test_atomic_write_preserves_existing_file_on_failure(self):
        destination = self.project / "settings.json"
        destination.write_text('{"original": true}')
        with patch("core.config.os.fsync", side_effect=OSError("disk failure")):
            with self.assertRaises(OSError):
                write_json(destination, {"changed": True})
        self.assertEqual(json.loads(destination.read_text()), {"original": True})
        self.assertEqual(list(self.project.glob(".recovery-*")), [])

    def test_symlink_storage_rejected(self):
        (self.project / ".recovery").symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            load_config(self.project)
        self.assertEqual(list(self.home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
