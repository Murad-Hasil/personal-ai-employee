# Quickstart: Phase 4 Platinum

**Branch**: `006-platinum-multi-model` | **Date**: 2026-03-11

---

## Prerequisites

- Local machine: Python 3.12+, `uv`, `git`, PM2 (`npm install -g pm2`)
- Cloud VM: Ubuntu 22.04 LTS (any provider)
- Private Git repository for vault sync (GitHub/GitLab)

---

## Local Setup

```bash
# 1. Clone and enter the project
git clone <project-repo> ~/personal-ai-employee
cd ~/personal-ai-employee/phase-4-platinum

# 2. Install dependencies
uv sync

# 3. Configure environment
cp .env.example .env
# Edit .env — set LLM_PROVIDER=anthropic, AGENT_ID=local, AGENT_DOMAIN=local
# Set ANTHROPIC_API_KEY, VAULT_PATH, VAULT_SYNC_REMOTE

# 4. Initialize vault sync
cd $VAULT_PATH
git init
git remote add origin $VAULT_SYNC_REMOTE
echo -e ".env\n*.secret\nsessions/\ncookies/\nIn_Progress/" >> .gitignore
git add .gitignore && git commit -m "init: vault sync"
git push -u origin main

# 5. Start local agent via PM2
cd ~/personal-ai-employee/phase-4-platinum
pm2 start ecosystem.local.config.js
pm2 startup && pm2 save
```

---

## Cloud VM Setup

```bash
# 1. SSH into VM
ssh ubuntu@<vm-ip>

# 2. Run the setup script (idempotent)
curl -fsSL <project-raw-url>/phase-4-platinum/setup_vm.sh | bash

# 3. Configure cloud .env
cd ~/personal-ai-employee/phase-4-platinum
cp .env.cloud.example .env
# Edit .env — set LLM_PROVIDER=groq, AGENT_ID=cloud, AGENT_DOMAIN=cloud
# Set GROQ_API_KEY, VAULT_PATH, VAULT_SYNC_REMOTE
# NOTE: Do NOT add ANTHROPIC_API_KEY or Odoo credentials on cloud VM

# 4. Start cloud agent
pm2 start ecosystem.cloud.config.js
pm2 startup && pm2 save

# 5. Verify
pm2 status
# Expected: watchdog=online, vault-sync=online, email-sentinel=online, health-sentinel=online
```

---

## Switching LLM Provider

```bash
# Edit .env on either machine
LLM_PROVIDER=groq          # or anthropic / openrouter
GROQ_MODEL=llama3-8b-8192  # optional override

# Restart
pm2 restart watchdog
```

---

## Running the Platinum Verification Test (Hand-off Scenario)

```bash
# On local machine — simulate an email arriving (Cloud processes first)
cat > $VAULT_PATH/Needs_Action/test_email_001.md << 'EOF'
---
task_type: email_triage
domain: cloud
status: pending
created_at: 2026-03-11T00:00:00Z
source: test
priority: 2
---
An email arrived from alice@example.com asking for a project status update.
Please draft a reply summarising this week's completed tasks.
EOF

# Watch cloud VM process it (within 60s after vault sync):
tail -f $VAULT_PATH/Logs/watchdog.log  # on cloud VM

# Expect:
# 1. Cloud agent claims file → In_Progress/cloud/test_email_001.md
# 2. Brain (Groq) drafts reply → Pending_Approval/test_email_001.md (domain: local)
# 3. Vault sync pushes Pending_Approval file to remote

# On local machine (after sync pulls):
# 4. Human reviews Pending_Approval/test_email_001.md
# 5. Human moves to Approved/ (or watchdog detects approval)
# 6. Local agent sends email via MCP → Done/test_email_001.md
```

---

## Monitoring

```bash
pm2 status                        # All process statuses
pm2 logs watchdog --lines 50      # Recent watchdog log
cat $VAULT_PATH/Logs/watchdog-state.json  # Sentinel health JSON
cat $VAULT_PATH/Dashboard.md      # Live CEO dashboard
```
