---
name: recovery
description: Safe recovery checkpoints, step-by-step rollbacks, and version safety net for AI-assisted coding and vibe-coding. Use to save working baselines, roll back 1 or N steps when edits break, and manage project snapshots.
---

# Recovery Tool Skill

Use this skill when you need to safeguard working code before an AI modification or restore a known-good baseline when an edit causes a regression.

## CLI Command Quick Reference

```bash
# Save a checkpoint before an edit or experiment
recovery save "Working baseline before refactoring authentication"

# List recent checkpoints (newest first, showing step offsets like [HEAD], [HEAD~1])
recovery list

# Roll back 1 step (to the immediate prior checkpoint)
recovery restore 1
# or
recovery rollback 1

# Roll back N steps (e.g. 3 steps back)
recovery restore 3

# Restore a specific checkpoint by ID
recovery restore cp_20261127_154000_123

# Check status, active tracking mode, and total snapshots
recovery status

# Configure mode (auto vs manual) or periodic interval
recovery config --mode auto --periodic true --interval 300
```

## How It Works

- **Storage:** Checkpoints are stored in `.recovery/snapshots/<id>/` with metadata in `.recovery/history.json`.
- **Ignored Files:** Automatically skips `.git`, `node_modules`, `venv`, `dist`, `.env`, and other build artifacts.
- **Double Safety Net:** Restoring automatically captures a safety snapshot of the active state before writing files, so you can never accidentally lose uncheckpointed work.
