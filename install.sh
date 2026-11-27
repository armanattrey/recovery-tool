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

# Ensure ~/.local/bin exists
mkdir -p "${BIN_DEST}"
mkdir -p "${GLOBAL_CONFIG_DIR}"

# 1. Install CLI executable
cp "${SCRIPT_DIR}/bin/recovery" "${BIN_DEST}/recovery"
chmod +x "${BIN_DEST}/recovery"

# Ensure ~/.local/bin is in PATH for this session if needed
if [[ ":$PATH:" != *":${BIN_DEST}:"* ]]; then
  export PATH="${BIN_DEST}:${PATH}"
  echo "ℹ️  Added ${BIN_DEST} to PATH for this installation session."
fi

# Detect non-interactive mode flags
AUTO_MODE="auto"
PERIODIC_ENABLED=false
PERIODIC_INTERVAL=300
TARGET_AI="all"

if [[ "$1" == "--auto" || "$2" == "--auto" ]]; then
  INTERACTIVE=false
  AUTO_MODE="auto"
elif [[ "$1" == "--manual" || "$2" == "--manual" ]]; then
  INTERACTIVE=false
  AUTO_MODE="manual"
elif [[ -t 0 ]]; then
  INTERACTIVE=true
else
  INTERACTIVE=false
fi

# 2. Interactive Setup Configuration
if [ "$INTERACTIVE" = true ]; then
  echo "------------------------------------------------------------------"
  echo "Step 1: Choose Operating Mode"
  echo "------------------------------------------------------------------"
  echo "How would you like Recovery Tool to manage checkpoints?"
  echo "  [1] Automatic (Recommended): Takes auto-checkpoints before AI"
  echo "      edits and prompts so you can roll back 1 or N steps anytime."
  echo "  [2] Manual: Only takes checkpoints when you explicitly run"
  echo "      'recovery save' or trigger a checkpoint command."
  echo ""
  read -p "Select mode [1/2] (default: 1): " mode_choice
  if [[ "$mode_choice" == "2" || "$mode_choice" =~ ^[Mm] ]]; then
    AUTO_MODE="manual"
  else
    AUTO_MODE="auto"
  fi

  if [ "$AUTO_MODE" = "auto" ]; then
    echo ""
    echo "Would you also like periodic time-based checkpoints (e.g. every 5 minutes)"
    echo "while you are actively building?"
    read -p "Enable periodic background snapshots? [y/N] (default: N): " periodic_choice
    if [[ "$periodic_choice" =~ ^[Yy] ]]; then
      PERIODIC_ENABLED=true
      read -p "Snapshot interval in minutes (default: 5): " interval_mins
      interval_mins="${interval_mins:-5}"
      PERIODIC_INTERVAL=$(( interval_mins * 60 ))
    fi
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

# 3. Write Global Configuration
cat > "${GLOBAL_CONFIG_DIR}/config.json" <<EOF
{
  "version": "1.0.0",
  "mode": "${AUTO_MODE}",
  "auto_before_edits": $( [ "$AUTO_MODE" = "auto" ] && echo true || echo false ),
  "periodic_enabled": ${PERIODIC_ENABLED},
  "periodic_interval_seconds": ${PERIODIC_INTERVAL},
  "max_checkpoints": 50,
  "ignored_patterns": [
    ".git",
    ".recovery",
    "node_modules",
    "__pycache__",
    ".DS_Store",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".turbo"
  ]
}
EOF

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
  cp "${SCRIPT_DIR}/plugins/codex/AGENTS.md" "${CODEX_DIR}/AGENTS.md" 2>/dev/null || true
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
echo "Periodic:   ${PERIODIC_ENABLED} (Interval: ${PERIODIC_INTERVAL}s)"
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
