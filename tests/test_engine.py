import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from core.config import load_config, save_config
from core.engine import get_history, restore_checkpoint, save_checkpoint


REPOSITORY = Path(__file__).resolve().parents[1]


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="recovery-engine-")
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.root = self.directory / "project"
        self.root.mkdir()
        self.home = self.directory / "home"
        self.home.mkdir()
        environment = patch.dict(os.environ, {"HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)
        self.document = self.root / "file.txt"
        self.document.write_text("original")

    def save(self, label="baseline"):
        return save_checkpoint(label, root_dir=self.root)

    def configure(self, **settings):
        config = load_config(self.root)
        config.update(settings)
        save_config(config, self.root)

    def test_same_timestamp_produces_independent_snapshots(self):
        with patch("core.engine.time.time", return_value=1000000000):
            first = self.save("first")
            self.document.write_text("second")
            second = self.save("second")
        self.assertNotEqual(first["id"], second["id"])
        snapshots = self.root / ".recovery/snapshots"
        self.assertEqual((snapshots / first["id"] / "file.txt").read_text(), "original")
        self.assertEqual((snapshots / second["id"] / "file.txt").read_text(), "second")

    def test_restore_with_one_checkpoint_limit_keeps_safety_copy(self):
        self.configure(max_checkpoints=1)
        original = self.save()
        self.document.write_text("before restore")
        restored = restore_checkpoint(original["id"], self.root)
        self.assertEqual(self.document.read_text(), "original")
        backup = get_history(self.root)[0]
        self.assertEqual(backup["id"], restored["safety_backup_id"])
        self.assertEqual(len(get_history(self.root)), 1)
        path = self.root / ".recovery/snapshots" / backup["id"] / "file.txt"
        self.assertEqual(path.read_text(), "before restore")

    def test_restore_preserves_nested_ignored_files(self):
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "source.py").write_text("original")
        self.save()
        (nested / "source.py").write_text("changed")
        (nested / ".env").write_text("secret")
        added = self.root / "added"
        added.mkdir()
        (added / ".env").write_text("keep this")
        (added / "temporary.txt").write_text("remove this")
        restore_checkpoint("1", self.root)
        self.assertEqual((nested / "source.py").read_text(), "original")
        self.assertEqual((nested / ".env").read_text(), "secret")
        self.assertEqual((added / ".env").read_text(), "keep this")
        self.assertFalse((added / "temporary.txt").exists())

    def test_ignored_type_conflict_is_rejected_before_mutation(self):
        self.save()
        self.document.unlink()
        self.document.mkdir()
        (self.document / ".env").write_text("keep")
        with self.assertRaisesRegex(ValueError, "contains ignored files"):
            restore_checkpoint("1", self.root)
        self.assertEqual((self.document / ".env").read_text(), "keep")
        self.assertEqual(len(get_history(self.root)), 1)

    def test_symlinks_are_saved_and_restored_without_following_them(self):
        external = self.directory / "outside"
        external.mkdir()
        (external / "secret").write_text("outside data")
        link = self.root / "linked"
        link.symlink_to(external, target_is_directory=True)
        dangling = self.root / "dangling"
        dangling.symlink_to(self.directory / "missing")
        original = self.save()
        snapshot = self.root / ".recovery/snapshots" / original["id"]
        self.assertTrue((snapshot / "linked").is_symlink())
        self.assertTrue((snapshot / "dangling").is_symlink())
        link.unlink()
        link.mkdir()
        (link / "temp").write_text("temporary")
        restore_checkpoint(original["id"], self.root)
        self.assertTrue(link.is_symlink())
        self.assertEqual((external / "secret").read_text(), "outside data")

    def test_symlink_destination_is_replaced_without_touching_target(self):
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "code").write_text("original")
        self.save()
        (nested / "code").unlink()
        nested.rmdir()
        external = self.directory / "outside"
        external.mkdir()
        (external / "code").write_text("untouched")
        nested.symlink_to(external, target_is_directory=True)
        restore_checkpoint("1", self.root)
        self.assertFalse(nested.is_symlink())
        self.assertEqual((nested / "code").read_text(), "original")
        self.assertEqual((external / "code").read_text(), "untouched")

    def test_corrupt_history_blocks_save_and_restore(self):
        self.save()
        path = self.root / ".recovery/history.json"
        path.write_text("{invalid")
        for operation in (self.save, lambda: restore_checkpoint("1", self.root)):
            with self.assertRaises(ValueError):
                operation()
        self.assertEqual(path.read_text(), "{invalid")
        self.assertEqual(self.document.read_text(), "original")

    def test_history_path_traversal_blocks_pruning_and_restore(self):
        self.configure(max_checkpoints=1)
        self.save()
        path = self.root / ".recovery/history.json"
        history = json.loads(path.read_text())
        history[0]["id"] = "../../outside"
        path.write_text(json.dumps(history))
        for operation in (self.save, lambda: restore_checkpoint("1", self.root)):
            with self.assertRaises(ValueError):
                operation()
        self.assertEqual(self.document.read_text(), "original")

    def test_copy_failure_does_not_publish_partial_checkpoint(self):
        self.save()
        history = get_history(self.root)
        with patch("core.engine.shutil.copy2", side_effect=OSError("copy failed")):
            with self.assertRaises(OSError):
                self.save("failed")
        self.assertEqual(get_history(self.root), history)
        self.assertEqual(len(list((self.root / ".recovery/snapshots").iterdir())), 1)

    def test_failed_restore_retains_source_and_safety_backup(self):
        self.configure(max_checkpoints=1)
        original = self.save()
        self.document.write_text("current")
        with patch("core.engine._restore_tree", side_effect=OSError("disk failure")):
            with self.assertRaisesRegex(RuntimeError, "Safety backup cp_"):
                restore_checkpoint("1", self.root)
        history = get_history(self.root)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[1]["id"], original["id"])
        backup_file = self.root / ".recovery/snapshots" / history[0]["id"] / "file.txt"
        self.assertEqual(backup_file.read_text(), "current")

    def test_delete_failure_is_reported(self):
        self.save()
        added = self.root / "added"
        added.write_text("retain on failure")
        original_unlink = Path.unlink

        def fail_for_added(path, *args, **kwargs):
            if path.resolve() == added.resolve():
                raise PermissionError("permission denied")
            return original_unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", fail_for_added):
            with self.assertRaisesRegex(RuntimeError, "permission denied"):
                restore_checkpoint("1", self.root)
        self.assertEqual(added.read_text(), "retain on failure")
        self.assertEqual(get_history(self.root)[0]["source"], "pre_restore_safety")

    def test_concurrent_saves_preserve_all_history_entries(self):
        processes = [
            subprocess.Popen(
                [sys.executable, str(REPOSITORY / "bin/recovery"), "save", f"save {index}"],
                cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for index in range(8)
        ]
        for process in processes:
            output, error = process.communicate(timeout=20)
            self.assertEqual(process.returncode, 0, output + error)
        history = get_history(self.root)
        self.assertEqual(len(history), 8)
        self.assertEqual(len({item["id"] for item in history}), 8)

    def test_zero_step_is_rejected_without_mutation(self):
        self.save()
        self.document.write_text("current")
        with self.assertRaisesRegex(ValueError, "out of range"):
            restore_checkpoint(0, self.root)
        self.assertEqual(self.document.read_text(), "current")
        self.assertEqual(len(get_history(self.root)), 1)

    def test_history_write_failure_preserves_previous_history(self):
        self.save()
        history = get_history(self.root)
        with patch("core.engine.write_json", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.save("unpublished")
        self.assertEqual(get_history(self.root), history)
        self.assertEqual(self.document.read_text(), "original")

    def test_snapshot_storage_symlink_is_rejected(self):
        storage = self.root / ".recovery"
        storage.mkdir()
        outside = self.directory / "outside"
        outside.mkdir()
        (storage / "snapshots").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            self.save()
        self.assertEqual(list(outside.iterdir()), [])

    def test_history_symlink_is_rejected(self):
        storage = self.root / ".recovery"
        storage.mkdir()
        outside = self.directory / "outside.json"
        outside.write_text("[]")
        (storage / "history.json").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            self.save()
        self.assertEqual(outside.read_text(), "[]")

    def test_restore_snapshot_symlink_is_rejected(self):
        checkpoint = self.save()
        snapshot = self.root / ".recovery/snapshots" / checkpoint["id"]
        (snapshot / "file.txt").unlink()
        snapshot.rmdir()
        outside = self.directory / "outside"
        outside.mkdir()
        (outside / "file.txt").write_text("outside")
        snapshot.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "missing or unsafe"):
            restore_checkpoint("1", self.root)
        self.assertEqual(self.document.read_text(), "original")

    def test_legacy_snapshot_id_remains_restorable(self):
        checkpoint = self.save()
        snapshots = self.root / ".recovery/snapshots"
        legacy_id = "cp_20260101_120000_123"
        (snapshots / checkpoint["id"]).rename(snapshots / legacy_id)
        path = self.root / ".recovery/history.json"
        history = json.loads(path.read_text())
        history[0]["id"] = legacy_id
        path.write_text(json.dumps(history))
        self.document.write_text("changed")
        restore_checkpoint(legacy_id, self.root)
        self.assertEqual(self.document.read_text(), "original")


if __name__ == "__main__":
    unittest.main()
