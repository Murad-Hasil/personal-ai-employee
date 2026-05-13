#!/usr/bin/env bash
# Idempotent setup script for Ubuntu 22.04 Cloud VM
# Usage: bash setup_vm.sh [PROJECT_REPO_URL] [VAULT_REPO_URL]
set -euo pipefail

PROJECT_REPO="${1:-}"
VAULT_REPO="${2:-}"
PROJECT_DIR="$HOME/personal-ai-employee"
VAULT_DIR="$HOME/AI_Employee_Vault"

echo "=== Phase 4 Platinum VM Setup ==="

# Step 1: System packages
command -v git >/dev/null 2>&1 || (sudo apt-get update -qq && sudo apt-get install -y -qq git curl python3 python3-pip nodejs npm)
echo "[OK] System packages"

# Step 2: PM2
command -v pm2 >/dev/null 2>&1 || sudo npm install -g pm2
echo "[OK] PM2"

# Step 3: uv
command -v uv >/dev/null 2>&1 || (curl -LsSf https://astral.sh/uv/install.sh | sh && source "$HOME/.cargo/env" 2>/dev/null || true)
echo "[OK] uv"

# Step 4: Clone project
if [ -n "$PROJECT_REPO" ] && [ ! -d "$PROJECT_DIR/.git" ]; then
  git clone "$PROJECT_REPO" "$PROJECT_DIR"
fi

# Step 5: Install Python deps
if [ -d "$PROJECT_DIR/phase-4-platinum" ]; then
  cd "$PROJECT_DIR/phase-4-platinum" && uv sync
  echo "[OK] Python dependencies"
fi

# Step 6: Clone vault
if [ -n "$VAULT_REPO" ] && [ ! -d "$VAULT_DIR/.git" ]; then
  git clone "$VAULT_REPO" "$VAULT_DIR"
fi

# Step 7: Configure .env if missing
if [ -d "$PROJECT_DIR/phase-4-platinum" ] && [ ! -f "$PROJECT_DIR/phase-4-platinum/.env" ]; then
  cp "$PROJECT_DIR/phase-4-platinum/.env.cloud.example" "$PROJECT_DIR/phase-4-platinum/.env"
  echo "[WARN] .env created from .env.cloud.example — edit it with your credentials"
fi

# Step 8: Start PM2
if [ -d "$PROJECT_DIR/phase-4-platinum" ]; then
  cd "$PROJECT_DIR/phase-4-platinum"
  pm2 start ecosystem.cloud.config.js --env production 2>/dev/null || true
  pm2 startup 2>/dev/null | tail -1 | bash 2>/dev/null || true
  pm2 save
  echo "[OK] PM2 started"
fi

echo "=== Setup complete. Run 'pm2 status' to verify. ==="
