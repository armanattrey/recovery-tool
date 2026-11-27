---
name: recovery
description: Snapshot and rollback engine for OpenAI Codex. Allows saving working versions and stepping back 1 or N checkpoints upon command.
---

# Recovery Tool for Codex

Use this skill when managing project versions or rolling back broken AI code generation in Codex.

## Commands

- `recovery save [label]`: Create a snapshot
- `recovery restore 1`: Roll back 1 step
- `recovery restore <N>`: Roll back N steps
- `recovery list`: List history
- `recovery status`: Show tracking state
