---
description: Roll back the project 1 or N steps to a previous working recovery checkpoint.
argument-hint: "[steps]"
---

# Roll back checkpoints

Requested number of steps follows.

$ARGUMENTS

Use 1 when the argument is empty. Otherwise require one positive integer, then run `recovery restore N` from the project root with that number. If the argument is invalid, explain the supported form before running a restore.

Report the actual result and the restored checkpoint ID. A successful restore creates a safety backup of tracked files. Ignored files are outside checkpoint coverage.

Examples include `/rollback`, `/rollback 2`, and `/rollback 3`.
