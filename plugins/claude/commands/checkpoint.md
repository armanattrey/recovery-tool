---
description: Save a recovery checkpoint of the current working state before making AI code changes.
---

# /checkpoint [label]

Save a recovery point so you can return to this exact working state if an edit causes regressions.

## Action

Run the following command in the terminal:

```bash
recovery save "$*"
```

If no label is provided, a timestamped checkpoint will automatically be created.
