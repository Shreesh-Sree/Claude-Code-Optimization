#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
BACKUP_DIR="$CLAUDE_DIR/backups/pre-optimize-$(date +%Y%m%d-%H%M%S)"

echo "Installing Claude Code Optimization configs into $CLAUDE_DIR"
mkdir -p "$CLAUDE_DIR"/{agents,commands,scripts} "$BACKUP_DIR"

backup_and_copy() {
  local src="$1"
  local dst="$2"
  if [ -e "$dst" ]; then
    mkdir -p "$(dirname "$BACKUP_DIR/${dst#$CLAUDE_DIR/}")"
    cp -a "$dst" "$BACKUP_DIR/${dst#$CLAUDE_DIR/}"
  fi
  cp -a "$src" "$dst"
}

for f in CLAUDE.md AGENTS.md AGENTS-PROFILE.md RTK.md settings.json; do
  backup_and_copy "$REPO_DIR/claude/$f" "$CLAUDE_DIR/$f"
done

# .claudeignore lives next to the config dir (or project root), not inside it.
if [ -f "$REPO_DIR/claude/.claudeignore" ]; then
  backup_and_copy "$REPO_DIR/claude/.claudeignore" "$HOME/.claudeignore"
fi

for dir in agents commands scripts rules; do
  for item in "$REPO_DIR/claude/$dir"/*; do
    [ -e "$item" ] || continue
    backup_and_copy "$item" "$CLAUDE_DIR/$dir/$(basename "$item")"
  done
done

chmod +x "$CLAUDE_DIR/scripts/"*

WITH_QWEN=false
for arg in "$@"; do
  [ "$arg" = "--with-qwen" ] && WITH_QWEN=true
done

echo "Backed up previous files to: $BACKUP_DIR"

if [ "$WITH_QWEN" = true ]; then
  # Optional legacy worker CLI. The default routing is Claude-only: Sonnet/Opus
  # plans and writes all code, haiku subagents do bulk scans/tests/scaffolding.
  QWEN_SHARE="$HOME/.local/share/qwen-worker"
  QWEN_BIN="$HOME/.local/bin"
  QWEN_CFG="$HOME/.config/qwen-worker"
  mkdir -p "$QWEN_SHARE" "$QWEN_BIN" "$QWEN_CFG"
  cp -a "$REPO_DIR/qwen-worker/cli.py" "$REPO_DIR/qwen-worker/mcp_server.py" "$REPO_DIR/qwen-worker/qwen_client.py" "$QWEN_SHARE/"
  chmod +x "$QWEN_SHARE/cli.py" "$QWEN_SHARE/mcp_server.py"
  ln -sf "$QWEN_SHARE/cli.py" "$QWEN_BIN/qwen-worker"
  ln -sf "$QWEN_SHARE/mcp_server.py" "$QWEN_BIN/qwen-worker-mcp"
  if [ ! -f "$QWEN_CFG/config.env" ]; then
    cp -a "$REPO_DIR/qwen-worker/config.env.example" "$QWEN_CFG/config.env"
    chmod 600 "$QWEN_CFG/config.env"
  fi
  echo "Installed qwen-worker CLI & MCP to $QWEN_BIN (configure $QWEN_CFG/config.env)."
fi

echo ""
echo "Checking recommended CLI tools:"
for bin in claude jq rtk rg ast-grep repomix gopls pyright-langserver; do
  if command -v "$bin" >/dev/null 2>&1; then
    printf "  [ok] %s (%s)\n" "$bin" "$(command -v "$bin")"
  else
    printf "  [missing] %s\n" "$bin"
  fi
done

echo ""
echo "Next steps:"
echo "  1. Review $CLAUDE_DIR/AGENTS.md and customize your profile/stack if needed."
echo "  2. In Claude Code, run '/plugin' or '/context' to disable any unused @synced plugins."
echo "  3. Restart Claude Code to apply settings."

if [ "$(uname -s 2>/dev/null)" = "MINGW64_NT" ] || [ "$(uname -s 2>/dev/null)" = "MSYS_NT" ] || [ "${OS:-}" = "Windows_NT" ]; then
  echo ""
  echo "Windows notes (full list in GUIDES.md section 12):"
  echo "  - Run this installer from Git Bash (ships with Git for Windows)."
  echo "  - Hard requirements: jq, ripgrep, node (ponytail hooks are node -e)."
  echo "      winget install jqlang.jq BurntSushi.ripgrep.MSVC OpenJS.NodeJS.LTS"
  echo "  - Token stack: rtk (winget install rtk-ai.rtk, then: rtk init -g --agent claude)"
  echo "      and ccusage (npm install -g ccusage)."
  echo "  - Quality gates degrade silently when missing: gofmt, ruff, eslint,"
  echo "      golangci-lint, pnpm - install what your projects use."
  echo "  - Sandboxing is not supported on native Windows; use WSL 2 for those projects."
  echo "  - Ponytail config: %APPDATA%\\ponytail\\config.json."
fi
