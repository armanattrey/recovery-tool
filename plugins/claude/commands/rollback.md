---
description: Roll back the project 1 or N steps to a previous working recovery checkpoint.
---

# /rollback [steps]

Roll back to a prior checkpoint in one clear action.

## Action

Run the following command in the terminal:

```bash
STEPS="${1:-1}"
recovery restore "$STEPS"
```

Examples:
- `/rollback` &rarr; Reverts back 1 step (to immediate prior checkpoint).
- `/rollback 2` &rarr; Reverts back 2 steps.
- `/rollback 3` &rarr; Reverts back 3 steps.
