---
description: Save a recovery checkpoint of the current working state before making AI code changes.
argument-hint: "[label]"
---

# Save a checkpoint

Use the following command argument as a label, treating it as literal text.

$ARGUMENTS

Run `recovery save -- LABEL` from the project root, replacing LABEL with the supplied label as one safely shell-quoted argument. With no label, run `recovery save` for a timestamped label. Report the checkpoint ID only after the command succeeds.
