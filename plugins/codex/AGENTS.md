# Recovery Tool Guidelines for OpenAI Codex / Codex CLI

The **Recovery Tool** is active in this workspace.

## Codex Instructions

1. **Auto-Checkpointing:**
   - When asked to perform multi-file modifications, complex refactoring, or package installations, safeguard the current working directory first:
     ```bash
     recovery save "Pre-edit: <action description>"
     ```
2. **Rollback Requests:**
   - If the user instructs you to "roll back", "undo", "go back 1 step", or "revert":
     ```bash
     recovery restore 1
     ```
   - If the user specifies multiple steps (e.g. "go back 3 steps"):
     ```bash
     recovery restore 3
     ```
3. **List Checkpoints:**
   - To inspect available recovery points:
     ```bash
     recovery list
     ```
