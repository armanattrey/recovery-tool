import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]


class PluginTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("claude"), "Claude Code CLI is unavailable")
    def test_claude_plugin_passes_host_validation(self):
        result = subprocess.run(
            [shutil.which("claude"), "plugin", "validate", str(REPOSITORY / "plugins/claude")],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_gemini_extension_context_and_skill_exist(self):
        root = REPOSITORY / "plugins/gemini"
        manifest = json.loads((root / "gemini-extension.json").read_text())
        self.assertTrue((root / manifest["contextFileName"]).is_file())
        self.assertTrue((root / "skills/recovery/SKILL.md").is_file())

    def test_gemini_status_hook_keeps_logs_out_of_json(self):
        hooks = json.loads((REPOSITORY / "plugins/gemini/hooks/hooks.json").read_text())
        hook = hooks["hooks"]["SessionStart"][0]["hooks"][0]
        self.assertEqual(hook["type"], "command")
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "recovery"
            executable.write_text("#!/bin/sh\nprintf 'Status output\\n'\nexit 0\n")
            executable.chmod(0o755)
            environment = dict(os.environ, PATH=directory + os.pathsep + os.environ["PATH"])
            result = subprocess.run(
                ["/bin/sh", "-c", hook["command"]],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout), {})
            self.assertIn("Status output", result.stderr)
            executable.write_text("#!/bin/sh\nexit 7\n")
            failed = subprocess.run(
                ["/bin/sh", "-c", hook["command"]],
                env=environment, capture_output=True, text=True,
            )
            self.assertEqual(failed.returncode, 7)
            self.assertEqual(failed.stdout, "")


if __name__ == "__main__":
    unittest.main()
