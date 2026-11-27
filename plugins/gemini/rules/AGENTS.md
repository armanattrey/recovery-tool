# Recovery Tool Safety Net Rules for AI Agents

You have the **Recovery Safety Net** tool installed in this environment.

## Core Operational Guidelines

1. **Pre-Edit Safety Net (Automatic Mode):**
   - Whenever you are about to make significant code modifications, refactorings, file creations, or run commands that touch files, check if a recovery checkpoint should be created.
   - If the project has `.recovery/config.json` with `"mode": "auto"`, or if the user asks you to take precautions, execute:
     `recovery save "Pre-edit: <short description of planned change>"`
   - This takes an instantaneous, zero-overhead snapshot of the working state.

2. **Rollback & Reversion (One-Click Undo):**
   - When the user says:
     - "Undo that", "Go back", "Revert to the previous version", "Roll back 1 step" &rarr; Execute `recovery restore 1` (or `recovery rollback 1`).
     - "Go back 2 steps", "Roll back 3 steps" &rarr; Execute `recovery restore <N>` (e.g. `recovery restore 2` or `recovery restore 3`).
     - "Show me my saved versions" or "List checkpoints" &rarr; Execute `recovery list`.
     - "Restore checkpoint <ID>" &rarr; Execute `recovery restore <ID>`.

3. **Post-Restore Safety Guarantee:**
   - Every restore action automatically saves a safety checkpoint of the active state before replacing files, ensuring that accidental rollbacks can also be undone.
   - Always confirm to the user what checkpoint was restored and summarize the files that returned to their verified state.
