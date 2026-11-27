---
name: recovery
description: Checkpoint saving, step-by-step rollbacks, and recovery history management for Claude Code.
---

# Recovery Tool for Claude Code

This skill enables Claude to capture working snapshots and roll back codebases without requiring manual git gymnastics or re-prompting.

## Usage Guide

- **Save Checkpoint:** `recovery save [label]`
- **List Checkpoints:** `recovery list`
- **Roll Back 1 Step:** `recovery restore 1` (or `recovery rollback 1`)
- **Roll Back N Steps:** `recovery restore <N>` (e.g. `recovery restore 3`)
- **Inspect Status:** `recovery status`

Always prefer calling `recovery restore` when the user asks to revert, undo, or step back rather than hallucinating reverse diffs.
