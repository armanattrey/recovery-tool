# Recovery Safety Net for Claude Code

This project utilizes the **Recovery Tool** (`recovery`) for instantaneous, zero-overhead checkpointing and rollbacks.

## Instructions for Claude

1. **Auto-Checkpointing Before Edits:**
   - Before executing code edits, refactorings, or modifications that alter multiple files, check if a recovery checkpoint is appropriate.
   - Run: `recovery save "Pre-edit: <summary of changes>"`
   - This ensures that if the edit causes regressions or unexpected errors, the user can restore in 1 command.

2. **Handling User Rollback Requests:**
   - When the user asks to "undo", "go back", "revert", or uses `/rollback`:
     - 1 step back: run `recovery restore 1`
     - N steps back: run `recovery restore <N>` (e.g. `recovery restore 2` or `recovery restore 3`)
     - View history: run `recovery list`
   - Never attempt to manually reverse-engineer broken edits with repair prompts if the user requested a rollback. Use `recovery restore` directly.

3. **Restoration Safety:**
   - `recovery restore` takes an automatic pre-restore safety snapshot before replacing files, ensuring no state is ever permanently lost.
