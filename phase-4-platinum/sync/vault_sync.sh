#!/usr/bin/env bash
# Automated vault sync: add/commit/pull/push
set -euo pipefail

VAULT_PATH="${VAULT_PATH:?VAULT_PATH must be set}"
VAULT_SYNC_REMOTE="${VAULT_SYNC_REMOTE:?VAULT_SYNC_REMOTE must be set}"
BRANCH="${VAULT_SYNC_BRANCH:-main}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOGS_DIR="$VAULT_PATH/Logs"

mkdir -p "$LOGS_DIR"

cd "$VAULT_PATH"

git add -A

if git diff --cached --quiet; then
  echo "$TIMESTAMP no-change" >> "$LOGS_DIR/last-sync.txt"
  exit 0
fi

git commit -m "sync: $TIMESTAMP" --allow-empty

if ! git pull --rebase origin "$BRANCH" 2>&1; then
  echo "CONFLICT $TIMESTAMP" >> "$LOGS_DIR/sync-conflicts.md"
  git rebase --abort 2>/dev/null || true
  exit 1
fi

git push origin "$BRANCH"
echo "$TIMESTAMP ok" >> "$LOGS_DIR/last-sync.txt"
