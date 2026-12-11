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

### Installer

Python 3 and Bash are required. For a Claude-only installation, run from this repository.

```bash
./install.sh --manual --target claude
```

Start a new Claude Code session to load `/checkpoint`, `/rollback`, and the recovery skill.

The installer places the CLI and Python modules in `~/.local/share/recovery-tool/` and a launcher in `~/.local/bin/recovery`. Add `~/.local/bin` to your shell's `PATH` if needed. The installed CLI works independently of the source checkout.

Use `--target gemini`, `--target codex`, `--target cursor`, or `--target all` to choose integrations. With no arguments in a terminal, `./install.sh` prompts for mode and target. Non-interactive invocation defaults to all integrations and auto mode.

```bash
./install.sh --auto --target codex
```

Codex installation preserves existing `~/.codex/AGENTS.md` instructions and maintains a marked Recovery Tool section. Cursor integration writes rules and Copilot instructions in the current workspace when the installer detects a supported workspace.

Global settings are saved in `~/.recovery/config.json`. Project settings in `.recovery/config.json` take precedence. Reinstallation updates the selected mode and preserves other global settings. Recovery metadata is excluded from snapshots even when a custom ignore list omits it.

The Gemini target installs a Gemini CLI extension and Antigravity skill and always-on rule. It does not enable background snapshots.

### Checkpoint modes

Manual checkpoints run through `recovery save` or an assistant's checkpoint command. Auto mode records the preference for agent-guided checkpoints. Actual automatic execution depends on the assistant loading and following its instructions or supporting the supplied hooks. Verify this in your assistant before relying on it.

Enable timed checkpoints with `recovery config --periodic true --interval 300`, then run `recovery watch` from the project directory. The watcher saves every configured interval until stopped with Ctrl-C. It runs in the foreground and does not install an OS background service.

### Claude installation locations

- Commands go in `~/.claude/commands/`.
- The recovery skill goes in `~/.claude/skills/recovery/`.
- Plugin metadata and instructions go in `~/.claude/plugins/recovery-tool/`.

The installer copies these files. Plugin registration and instruction loading depend on the host assistant. The directly installed commands and skill are available after starting a new session.

### Reviewing installation

Review `install.sh` and `core/` before installation. The installer writes local configuration and integration files for the selected targets. The snapshot engine copies local files, and restore replaces workspace files after taking a safety snapshot. `.env` is excluded by the default ignore list. Existing custom ignore lists take precedence.

Security-scanner findings should be reviewed against their exact rule and file location. A successful scratch-folder test covers that save/restore case only.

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

# Enable five-minute snapshots, then start the watcher
recovery config --periodic true --interval 300
recovery watch
```

---

## Safety Features

- **Restore backup:** A restore records a safety snapshot before replacing tracked files. Ignored files are outside checkpoint coverage.
- **Ignored files:** `.git`, `.recovery`, `.env`, dependency folders, build outputs, and other configured patterns are excluded from snapshots.
