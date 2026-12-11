# Recovery Tool Guidelines for OpenAI Codex

Before changing project files, run `recovery config` from the project root to read the effective mode. In auto mode, save one checkpoint before the first edit in a file-changing task with `recovery save "Pre-edit: <summary>"`. In manual mode, save when the user asks. If a required save fails, report the error and stop before editing.

Automatic checkpointing depends on the assistant following these instructions. Periodic settings have no background scheduler in this repository.

When the user asks to undo, go back, revert, or roll back, run `recovery restore 1`, or `recovery restore N` for the requested positive number of steps. Use `recovery list` to inspect checkpoint IDs and `recovery restore ID` to select an exact checkpoint.

Report the actual command result. A successful restore creates a safety backup of tracked files. Ignored files are outside checkpoint coverage. Verify the restored project before describing it as working.
