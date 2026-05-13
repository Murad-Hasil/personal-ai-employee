#!/usr/bin/env bash
# Smoke test for quickstart.md steps.
# Usage: VAULT_PATH=/path/to/vault bash quickstart_validation.sh
set -euo pipefail

VAULT_PATH="${VAULT_PATH:-}"
PASS="[PASS]"
FAIL="[FAIL]"
ERRORS=0

check() {
  local desc="$1"
  if eval "$2" >/dev/null 2>&1; then
    echo "$PASS $desc"
  else
    echo "$FAIL $desc"
    ERRORS=$((ERRORS + 1))
  fi
}

check "uv is installed"            "command -v uv"
check "git is installed"           "command -v git"
check "python 3.12+ available"     "python3 --version | grep -E '3\.1[2-9]'"
check ".env exists"                "[ -f .env ]"
check "VAULT_PATH set"             "[ -n '$VAULT_PATH' ]"
check "Needs_Action dir exists"    "[ -d '$VAULT_PATH/Needs_Action' ]"
check "In_Progress dir exists"     "[ -d '$VAULT_PATH/In_Progress' ]"
check "Pending_Approval dir exists" "[ -d '$VAULT_PATH/Pending_Approval' ]"
check "Logs dir exists"            "[ -d '$VAULT_PATH/Logs' ]"

if [ $ERRORS -gt 0 ]; then
  echo "--- $ERRORS check(s) failed ---"
  exit 1
else
  echo "--- All checks passed ---"
fi
