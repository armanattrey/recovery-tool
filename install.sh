#!/usr/bin/env bash
# ==============================================================================
# 🛡️  Recovery Tool - Universal Multi-AI Installer
# Installs the Recovery Tool CLI and registers plugins for:
# - Google Gemini / Antigravity
# - Anthropic Claude Code
# - OpenAI Codex / Codex CLI
# - Cursor IDE & GitHub Copilot
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DEST="${HOME}/.local/bin"
GLOBAL_CONFIG_DIR="${HOME}/.recovery"

echo ""
echo "=================================================================="
echo "  🛡️  Welcome to the Recovery Tool Multi-AI Installer"
echo "  Zero-friction checkpoints & rollbacks for AI vibe-coding"
echo "=================================================================="
echo ""

# Parse arguments before changing any files.
AUTO_MODE="auto"
TARGET_AI="all"
INTERACTIVE=false
if [[ $# -eq 0 && -t 0 ]]; then
  INTERACTIVE=true
fi
while [[ $# -gt 0 ]]; do
  case "$1" in
    --auto) AUTO_MODE="auto"; shift ;;
    --manual) AUTO_MODE="manual"; shift ;;
    --target)
      case "${2:-}" in
        all|gemini|claude|codex|cursor) TARGET_AI="$2" ;;
        *) echo "Invalid target. Choose all, gemini, claude, codex, or cursor." >&2; exit 1 ;;
      esac
      shift 2
      ;;
    --help|-h)
      echo "Usage: ./install.sh [--auto|--manual] [--target all|gemini|claude|codex|cursor]"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done
command -v python3 >/dev/null || { echo "Python 3 is required." >&2; exit 1; }

# 2. Interactive Setup Configuration
if [ "$INTERACTIVE" = true ]; then
  echo "------------------------------------------------------------------"
  echo "Step 1: Choose Operating Mode"
  echo "------------------------------------------------------------------"
  echo "How would you like Recovery Tool to manage checkpoints?"
  echo "  [1] Automatic: Requests agent-guided checkpoints before AI"
  echo "      edits when the assistant follows the installed instructions."
  echo "  [2] Manual: Only takes checkpoints when you explicitly run"
  echo "      'recovery save' or trigger a checkpoint command."
  echo ""
  read -p "Select mode [1/2] (default: 1): " mode_choice
  if [[ "$mode_choice" == "2" || "$mode_choice" =~ ^[Mm] ]]; then
    AUTO_MODE="manual"
  else
    AUTO_MODE="auto"
  fi

  echo ""
  echo "------------------------------------------------------------------"
  echo "Step 2: Target AI Assistants"
  echo "------------------------------------------------------------------"
  echo "Which AI models / assistants are you installing for?"
  echo "  [1] All AI Models (Gemini/Antigravity, Claude, Codex, Cursor) [Default]"
  echo "  [2] Google Gemini / Antigravity"
  echo "  [3] Anthropic Claude Code"
  echo "  [4] OpenAI Codex / Codex CLI"
  echo "  [5] Cursor IDE / GitHub Copilot"
  read -p "Select AI target [1-5] (default: 1): " target_choice
  case "$target_choice" in
    2) TARGET_AI="gemini" ;;
    3) TARGET_AI="claude" ;;
    4) TARGET_AI="codex" ;;
    5) TARGET_AI="cursor" ;;
    *) TARGET_AI="all" ;;
  esac
fi

# Keep the CLI and its imports together, independent of the source checkout.
TOOL_DEST="${HOME}/.local/share/recovery-tool"
mkdir -p "${BIN_DEST}" "${TOOL_DEST}/bin" "${TOOL_DEST}/core" "${GLOBAL_CONFIG_DIR}"
cp "${SCRIPT_DIR}/bin/recovery" "${TOOL_DEST}/bin/recovery"
cp "${SCRIPT_DIR}"/core/*.py "${TOOL_DEST}/core/"
chmod +x "${TOOL_DEST}/bin/recovery"
# A launcher avoids relying on Python's treatment of symlinked script paths.
{
  echo '#!/usr/bin/env bash'
  printf 'exec %q "$@"\n' "${TOOL_DEST}/bin/recovery"
} > "${BIN_DEST}/recovery"
chmod +x "${BIN_DEST}/recovery"
if [[ ":$PATH:" != *":${BIN_DEST}:"* ]]; then
  echo 'Add ~/.local/bin to your shell PATH to run recovery by name.'
fi

# Preserve custom settings and use the same defaults as the CLI.
python3 - "${SCRIPT_DIR}" "${GLOBAL_CONFIG_DIR}/config.json" "${AUTO_MODE}" <<'PYCONFIG'
import json
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from core.config import DEFAULT_CONFIG
path = Path(sys.argv[2])
config = dict(DEFAULT_CONFIG)
if path.exists():
    config.update(json.loads(path.read_text()))
config.update(mode=sys.argv[3], auto_before_edits=sys.argv[3] == "auto")
temporary = path.with_suffix(".json.tmp")
temporary.write_text(json.dumps(config, indent=2) + "\n")
temporary.replace(path)
PYCONFIG

# Helper for uppercase
to_upper() {
  echo "$1" | tr '[:lower:]' '[:upper:]'
}

MODE_UPPER=$(to_upper "$AUTO_MODE")

echo ""
echo "✓ Saved global recovery settings (${MODE_UPPER} mode) to ${GLOBAL_CONFIG_DIR}/config.json"

# 4. Install Platform-Specific Plugins

# (A) Google Gemini / Antigravity
if [[ "$TARGET_AI" == "all" || "$TARGET_AI" == "gemini" ]]; then
  GEMINI_PLUGIN_DIR="${HOME}/.gemini/config/plugins/recovery-tool"
  mkdir -p "${GEMINI_PLUGIN_DIR}/skills/recovery" "${GEMINI_PLUGIN_DIR}/rules"
  cp "${SCRIPT_DIR}/plugins/gemini/plugin.json" "${GEMINI_PLUGIN_DIR}/plugin.json"
  cp "${SCRIPT_DIR}/plugins/gemini/rules/AGENTS.md" "${GEMINI_PLUGIN_DIR}/rules/AGENTS.md"
  cp "${SCRIPT_DIR}/plugins/gemini/skills/recovery/SKILL.md" "${GEMINI_PLUGIN_DIR}/skills/recovery/SKILL.md"
  cp "${SCRIPT_DIR}/plugins/gemini/hooks.json" "${GEMINI_PLUGIN_DIR}/hooks.json"
  echo "✓ Registered plugin for Google Gemini / Antigravity: ${GEMINI_PLUGIN_DIR}"
fi

# (B) Anthropic Claude Code
if [[ "$TARGET_AI" == "all" || "$TARGET_AI" == "claude" ]]; then
  CLAUDE_PLUGIN_DIR="${HOME}/.claude/plugins/recovery-tool"
  CLAUDE_COMMANDS_DIR="${HOME}/.claude/commands"
  CLAUDE_SKILLS_DIR="${HOME}/.claude/skills/recovery"
  mkdir -p "${CLAUDE_PLUGIN_DIR}/.claude-plugin" "${CLAUDE_COMMANDS_DIR}" "${CLAUDE_SKILLS_DIR}"
  cp "${SCRIPT_DIR}/plugins/claude/.claude-plugin/plugin.json" "${CLAUDE_PLUGIN_DIR}/.claude-plugin/plugin.json"
  cp "${SCRIPT_DIR}/plugins/claude/CLAUDE.md" "${CLAUDE_PLUGIN_DIR}/CLAUDE.md"
  cp "${SCRIPT_DIR}/plugins/claude/commands/checkpoint.md" "${CLAUDE_COMMANDS_DIR}/checkpoint.md"
  cp "${SCRIPT_DIR}/plugins/claude/commands/rollback.md" "${CLAUDE_COMMANDS_DIR}/rollback.md"
  cp "${SCRIPT_DIR}/plugins/claude/skills/recovery/SKILL.md" "${CLAUDE_SKILLS_DIR}/SKILL.md"
  echo "✓ Registered plugin for Anthropic Claude Code: ${CLAUDE_PLUGIN_DIR} (/checkpoint, /rollback)"
fi

# (C) OpenAI Codex / Codex CLI
if [[ "$TARGET_AI" == "all" || "$TARGET_AI" == "codex" ]]; then
  CODEX_DIR="${HOME}/.codex"
  CODEX_SKILLS_DIR="${CODEX_DIR}/skills/recovery"
  mkdir -p "${CODEX_SKILLS_DIR}"
  # Preserve user instructions and replace only our managed section on reinstall.
  python3 - "${SCRIPT_DIR}/plugins/codex/AGENTS.md" "${CODEX_DIR}/AGENTS.md" <<'PYAGENTS'
import sys
from pathlib import Path
source, destination = map(Path, sys.argv[1:])
start = "<!-- recovery-tool:start -->"
end = "<!-- recovery-tool:end -->"
existing = destination.read_text() if destination.exists() else ""
block = start + "\n" + source.read_text().rstrip() + "\n" + end
if start in existing or end in existing:
    if existing.count(start) != 1 or existing.count(end) != 1 or existing.index(end) < existing.index(start):
        raise SystemExit("Invalid Recovery Tool markers in AGENTS.md. Existing instructions preserved.")
    first = existing.index(start)
    last = existing.index(end) + len(end)
    updated = existing[:first] + block + existing[last:]
else:
    updated = existing + ("\n\n" if existing else "") + block + "\n"
temporary = destination.with_suffix(".md.tmp")
temporary.write_text(updated)
temporary.replace(destination)
PYAGENTS
  cp "${SCRIPT_DIR}/plugins/codex/skills/recovery/SKILL.md" "${CODEX_SKILLS_DIR}/SKILL.md"
  echo "✓ Registered plugin for OpenAI Codex / Codex CLI: ${CODEX_SKILLS_DIR}"
fi

# (D) Cursor & Copilot Workspace Integration
if [[ "$TARGET_AI" == "all" || "$TARGET_AI" == "cursor" ]]; then
  if [ -d ".cursor" ] || [ -f "package.json" ] || [ -f ".git" ]; then
    mkdir -p .cursor/rules .github
    cp "${SCRIPT_DIR}/plugins/cursor/rules/recovery.mdc" .cursor/rules/recovery.mdc 2>/dev/null || true
    cp "${SCRIPT_DIR}/plugins/cursor/copilot-instructions.md" .github/copilot-instructions.md 2>/dev/null || true
    echo "✓ Linked Cursor rules and Copilot instructions in current workspace."
  fi
fi

echo ""
echo "=================================================================="
echo "🎉 Recovery Tool Successfully Installed!"
echo "=================================================================="
echo "Executable: ${BIN_DEST}/recovery"
echo "Mode:       ${MODE_UPPER}"
echo "Automatic saves depend on assistant integration. Periodic scheduling is unavailable."
if [[ "$TARGET_AI" == "all" || "$TARGET_AI" == "claude" ]]; then
  echo "Start a new Claude Code session to load /checkpoint, /rollback, and the recovery skill."
fi
echo ""
echo "Quick Commands:"
echo "  recovery save \"Working baseline\"    -> Save a manual checkpoint"
echo "  recovery restore 1                   -> Roll back 1 step"
echo "  recovery restore <N>                 -> Roll back N steps (e.g. 3)"
echo "  recovery list                        -> List all saved checkpoints"
echo "  recovery status                      -> Check tracking status"
echo ""
echo "In your AI assistant, simply ask:"
echo "  'Save a recovery checkpoint' or 'Roll back 1 step'"
echo "=================================================================="
echo ""
