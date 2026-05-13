#!/usr/bin/env bash
# One-time vault sync initialisation.
# Usage: VAULT_PATH=/path/to/vault VAULT_SYNC_REMOTE=git@... bash init_vault_sync.sh
set -euo pipefail

VAULT_PATH="${VAULT_PATH:?VAULT_PATH must be set}"
VAULT_SYNC_REMOTE="${VAULT_SYNC_REMOTE:?VAULT_SYNC_REMOTE must be set}"
BRANCH="${VAULT_SYNC_BRANCH:-main}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$VAULT_PATH"

# Init git if not already a repo
if [ ! -d ".git" ]; then
  git init -b "$BRANCH"
  echo "[OK] Git repo initialised"
fi

# Install gitignore
cp "$SCRIPT_DIR/.gitignore.vault" .gitignore
git add .gitignore
git commit -m "init: vault gitignore" --allow-empty
echo "[OK] .gitignore installed"

# Add remote if missing
if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$VAULT_SYNC_REMOTE"
  echo "[OK] Remote added: $VAULT_SYNC_REMOTE"
else
  echo "[SKIP] Remote already set: $(git remote get-url origin)"
fi

# Push
git push -u origin "$BRANCH" 2>/dev/null || echo "[WARN] Push failed — check credentials"
echo "=== Vault sync initialised. ==="
