# Recovery Tool

A multi-model checkpoint and rollback utility for AI coding assistants. It allows developers and coding agents to capture project snapshots and roll back one or multiple steps whenever an edit breaks working code.

---

## Supported AI Models and Agents

This repository includes native plugin integrations and configuration files tailored for:

- **Google Gemini & Antigravity IDE** (`plugins/gemini`)
- **Anthropic Claude Code** (`plugins/claude`)
- **OpenAI Codex & Codex CLI** (`plugins/codex`)
- **Cursor IDE & GitHub Copilot** (`plugins/cursor`)

---

## Installation

### Automatic Cross-Agent Installer

Run the installer script from the root of this repository:

```bash
./install.sh
```

The script interactively asks:
1. **Operating Mode:**
   - **Automatic:** Takes a recovery checkpoint before AI tool executions and file modifications.
   - **Manual:** Only saves checkpoints when explicitly requested.
2. **Periodic Snapshots:**
   - Choose whether to enable automated background checkpoints at regular intervals (e.g., every 5 minutes).
3. **Target Platforms:**
   - Choose which AI assistant plugins to register on your system.

To install non-interactively in automatic mode:

```bash
./install.sh --auto
```

---

## Agent Instructions for Automated Installation

When an AI assistant is asked to install this repository, it should follow the instructions below corresponding to its runtime environment:

### For Google Gemini & Antigravity
1. Copy `bin/recovery` to a directory in `PATH` (e.g. `~/.local/bin/recovery`).
2. Copy `plugins/gemini/` contents to `~/.gemini/config/plugins/recovery-tool/`.
3. The plugin will register the `recovery` skill, rules in `rules/AGENTS.md`, and `hooks.json`.

### For Anthropic Claude Code
1. Ensure `recovery` is available in the shell `PATH`.
2. Copy `plugins/claude/.claude-plugin/` and `plugins/claude/CLAUDE.md` to `~/.claude/plugins/recovery-tool/` (or current workspace).
3. Copy `plugins/claude/commands/*.md` to `~/.claude/commands/` for `/checkpoint` and `/rollback` slash command support.

### For OpenAI Codex
1. Ensure `recovery` is executable in `PATH`.
2. Add the skill definition in `plugins/codex/skills/recovery/SKILL.md` to `~/.codex/skills/recovery/`.
3. Include the guidelines from `plugins/codex/AGENTS.md` in the workspace or system prompt.

### For Cursor & Copilot
1. Copy `plugins/cursor/rules/recovery.mdc` to `.cursor/rules/recovery.mdc` in the target project.
2. Copy `plugins/cursor/copilot-instructions.md` to `.github/copilot-instructions.md`.

---

## CLI Usage

```bash
# Save a new checkpoint
recovery save "Working authentication flow"

# Roll back 1 step (immediate previous checkpoint)
recovery restore 1
# or
recovery rollback 1

# Roll back multiple steps (e.g., 3 steps)
recovery restore 3

# View list of saved checkpoints
recovery list

# Check active mode and status
recovery status

# Update configuration
recovery config --mode manual
```

---

## Safety Features

- **Double Safety Net:** Restoring automatically captures a pre-restore backup of the current workspace before files are overwritten.
- **Ignored Directories:** Automatically filters out `.git`, `node_modules`, `venv`, `dist`, and temporary cache files.
