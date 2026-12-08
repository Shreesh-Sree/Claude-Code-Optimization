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

for f in CLAUDE.md AGENTS.md RTK.md settings.json; do
  backup_and_copy "$REPO_DIR/claude/$f" "$CLAUDE_DIR/$f"
done

for dir in agents commands scripts; do
  for item in "$REPO_DIR/claude/$dir"/*; do
    [ -e "$item" ] || continue
    backup_and_copy "$item" "$CLAUDE_DIR/$dir/$(basename "$item")"
  done
done

chmod +x "$CLAUDE_DIR/scripts/"*

echo "Backed up previous files to: $BACKUP_DIR"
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
