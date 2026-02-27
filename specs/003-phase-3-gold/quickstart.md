# Quickstart Guide: Phase 3 — Gold Tier

**Feature**: 003-phase-3-gold  
**Prerequisites**: Phase 2 (Silver Tier) must be fully operational  
**Estimated Setup Time**: 30 minutes

---

## Prerequisites Check

Before starting Phase 3, verify Phase 2 is working:

```bash
cd /home/brownie/projects/personal-ai-employee

# 1. Check Phase 2 vault is initialized
ls AI_Employee_Vault/
# Should see: Inbox, Needs_Action, Plans, Approved, Rejected, Done, Logs, Accounting, Briefings

# 2. Check Phase 2 watchers exist
ls phase-2-silver/
# Should see: gmail_watcher.py, approval_watcher.py, run_orchestrator.py

# 3. Verify Phase 2 .env is configured
cat phase-2-silver/.env | grep -E "VAULT_PATH|ANTHROPIC_API_KEY|GOOGLE"
# All variables should have real values (not placeholders)
```

**If any check fails**: Complete Phase 2 setup first before proceeding.

---

## Phase 3 Setup (3 Steps)

### Step 1: Create Phase 3 Project Structure

```bash
# Initialize Phase 3 directory and dependencies
cd /home/brownie/projects/personal-ai-employee
mkdir -p phase-3-gold
cd phase-3-gold

# Initialize UV project
uv init --python 3.12
uv python pin 3.12

# Add dependencies
uv add anthropic watchdog python-dotenv google-api-python-client google-auth-oauthlib google-auth-httplib2 python-frontmatter pandas psutil

# Add dev dependencies
uv add --dev pytest

# Create module directories
mkdir -p orchestrator/prompts
mkdir -p sentinels
touch orchestrator/__init__.py
touch sentinels/__init__.py
```

---

### Step 2: Configure Environment Variables

**Create `.env`** (copy from Phase 2 and extend):

```bash
cd phase-3-gold

# Copy Phase 2 .env as starting point
cp ../phase-2-silver/.env .env

# Add Phase 3-specific variables
cat >> .env << 'EOF'

# ============================================
# Phase 3 Gold Tier Configuration
# ============================================

# Odoo Integration (optional — set ODOO_ENABLED=false to skip)
ODOO_ENABLED=false
ODOO_URL=http://localhost:8069
ODOO_DB=demo
ODOO_USERNAME=admin
ODOO_PASSWORD=admin

# Watchdog Configuration
WATCHDOG_CHECK_INTERVAL=60  # seconds
CRASH_LOOP_THRESHOLD=5      # restarts
CRASH_LOOP_WINDOW=600       # 10 minutes

# PID File Locations (for watchdog monitoring)
GMAIL_WATCHER_PID_FILE=/tmp/gmail_watcher.pid
APPROVAL_WATCHER_PID_FILE=/tmp/approval_watcher.pid

# Audit Log Configuration
AUDIT_LOG_MAX_SIZE_MB=100
AUDIT_LOG_KEEP_COUNT=10
EOF
```

**Verify .env**:
```bash
# Should have all Phase 2 + Phase 3 variables
cat .env | grep -E "VAULT_PATH|ODOO_ENABLED|WATCHDOG"
```

---

### Step 3: Initialize Vault Files

**Create Business Goals Template**:

```bash
cat > $VAULT_PATH/Business_Goals.md << 'EOF'
---
fiscal_year: 2026
current_quarter: "Q1 2026"
quarterly_target: 50000.00
annual_target: 200000.00
currency: "USD"
last_updated: "2026-02-20T10:00:00Z"
---

# Strategic Business Goals

## Q1 2026 Objectives
- Revenue: $50,000
- New clients: 10
- Product launches: Feature X

## Annual 2026 Goals  
- Revenue: $200,000
- Active clients: 50+
- Market expansion: 3 regions
EOF

echo "✅ Created Business_Goals.md"
```

**Create Bank Transactions Template**:

```bash
cat > $VAULT_PATH/Bank_Transactions.md << 'EOF'
---
last_sync: "2026-02-20T10:00:00Z"
transaction_count: 0
total_revenue_ytd: 0.00
total_expenses_ytd: 0.00
---

# Bank Transactions

| Transaction ID | Date       | Amount  | Category | Description | Synced to Odoo | Odoo Entry ID | Sync Error |
|----------------|------------|---------|----------|-------------|----------------|---------------|------------|
|                |            |         |          |             |                |               |            |
EOF

echo "✅ Created Bank_Transactions.md"
```

**Initialize Log Files**:

```bash
cd $VAULT_PATH/Logs

# Create empty log files
touch claude-usage.jsonl
touch audit.jsonl
echo '{}' > watchdog-state.json

echo "✅ Initialized Phase 3 log files"
```

---

## Verification Tests

### Test 1: Business Intelligence Module

```bash
cd phase-3-gold

# Test Business Goals parsing
uv run python -c "
from pathlib import Path
from orchestrator.business_intelligence import load_business_goals, load_transactions
import os

vault_path = Path(os.getenv('VAULT_PATH'))
goals = load_business_goals(vault_path)
print(f'✅ Loaded goals: Q{goals[\"current_quarter\"]} target = \${goals[\"quarterly_target\"]}')

transactions = load_transactions(vault_path)
print(f'✅ Loaded {len(transactions)} transactions')
"
```

**Expected Output**:
```
✅ Loaded goals: QQ1 2026 target = $50000.00
✅ Loaded 0 transactions
```

---

### Test 2: CEO Briefing Generation

```bash
# Simulate Monday 8 AM
uv run python -c "
from pathlib import Path
from orchestrator.ceo_briefing import should_generate_briefing, generate_briefing
from datetime import datetime
import os

vault_path = Path(os.getenv('VAULT_PATH'))

# Check if briefing should be generated (will be False unless today is Monday 8+ AM)
now = datetime.now()
should_gen = should_generate_briefing(now, vault_path)
print(f'Should generate briefing now: {should_gen}')

# If Monday, generate briefing
if should_gen:
    from orchestrator.vault import Vault
    vault = Vault(vault_path)
    briefing_file = generate_briefing(vault, now.date())
    print(f'✅ Generated briefing: {briefing_file}')
else:
    print('⏭️  Skipping (not Monday 8 AM)')
"
```

---

### Test 3: Watchdog Process

```bash
# Start watchdog in background
uv run python watchdog.py &
WATCHDOG_PID=$!

echo "✅ Watchdog started (PID: $WATCHDOG_PID)"

# Check watchdog state after 5 seconds
sleep 5
cat $VAULT_PATH/Logs/watchdog-state.json | jq '.'

# Expected: JSON with gmail_watcher and approval_watcher entries

# Stop watchdog
kill $WATCHDOG_PID
echo "✅ Watchdog stopped"
```

---

### Test 4: Audit Logging

```bash
uv run python -c "
from pathlib import Path
from orchestrator.audit_logger import AuditLogger
import os

vault_path = Path(os.getenv('VAULT_PATH'))
logger = AuditLogger(vault_path)

# Log a test action
logger.log(
    action='send_email',
    target='test@example.com',
    outcome='success',
    metadata={'subject': 'Test', 'message_id': 'test123'}
)

print('✅ Audit log entry written')

# Verify entry
import json
with open(vault_path / 'Logs' / 'audit.jsonl') as f:
    last_line = f.readlines()[-1]
    entry = json.loads(last_line)
    print(f'   Action: {entry[\"action\"]}, Target: {entry[\"target\"]}, Outcome: {entry[\"outcome\"]}')
"
```

**Expected Output**:
```
✅ Audit log entry written
   Action: send_email, Target: test@example.com, Outcome: success
```

---

## Running Phase 3

### Option 1: Manual Orchestrator Run (for testing)

```bash
cd phase-3-gold
uv run python run_orchestrator.py
```

**What it does**:
1. Loads Business Goals and Transactions
2. Updates Dashboard with revenue metrics
3. Checks if CEO briefing should be generated (Monday 8 AM)
4. Runs Phase 2 orchestrator loop with Phase 3 enhancements
5. Logs all actions to audit.jsonl

---

### Option 2: Start All Processes (production mode)

```bash
# Terminal 1: Gmail Watcher
cd phase-2-silver
uv run python gmail_watcher.py

# Terminal 2: Approval Watcher
cd phase-2-silver
uv run python approval_watcher.py

# Terminal 3: Watchdog (monitors watchers)
cd phase-3-gold
uv run python watchdog.py

# Terminal 4: Orchestrator (run on demand or via cron)
cd phase-3-gold
uv run python run_orchestrator.py
```

**Recommended**: Use `tmux` or `screen` for multiple terminals:

```bash
# Create tmux session with 4 panes
tmux new-session -d -s ai-employee
tmux split-window -h
tmux split-window -v
tmux select-pane -t 0
tmux split-window -v

# Start each process in a pane
tmux send-keys -t ai-employee:0.0 'cd phase-2-silver && uv run python gmail_watcher.py' C-m
tmux send-keys -t ai-employee:0.1 'cd phase-2-silver && uv run python approval_watcher.py' C-m
tmux send-keys -t ai-employee:0.2 'cd phase-3-gold && uv run python watchdog.py' C-m
tmux send-keys -t ai-employee:0.3 'cd phase-3-gold && uv run python run_orchestrator.py' C-m

# Attach to session
tmux attach -t ai-employee
```

---

## Common Issues & Troubleshooting

### Issue 1: "Business_Goals.md not found"

**Solution**: Create the file manually (see Step 3 above) or run vault setup:
```bash
uv run python -c "from orchestrator.vault_setup import run; run()"
```

---

### Issue 2: "Odoo authentication failed"

**Solution**: Either:
1. Disable Odoo: Set `ODOO_ENABLED=false` in .env
2. Fix credentials: Check `ODOO_URL`, `ODOO_DB`, `ODOO_USERNAME`, `ODOO_PASSWORD`

---

### Issue 3: Watchdog not restarting crashed watcher

**Check watchdog state**:
```bash
cat $VAULT_PATH/Logs/watchdog-state.json | jq '.gmail_watcher'
```

**If `crash_loop_disabled: true`**:
- Reset crash loop counter manually:
```bash
echo '{"gmail_watcher":{"pid":0,"restart_count":0,"crash_loop_disabled":false}}' > $VAULT_PATH/Logs/watchdog-state.json
```
- Restart watchdog

---

### Issue 4: CEO briefing not generating

**Check conditions**:
```bash
# Is today Monday?
date +%A

# Is it past 8 AM?
date +%H

# Does briefing already exist?
ls $VAULT_PATH/Briefings/BRIEFING_*.md
```

**Force generation** (for testing):
```bash
uv run python -c "
from pathlib import Path
from orchestrator.ceo_briefing import generate_briefing
from orchestrator.vault import Vault
from datetime import date
import os

vault = Vault(Path(os.getenv('VAULT_PATH')))
generate_briefing(vault, date.today())
print('✅ Briefing generated (forced)')
"
```

---

## Next Steps

1. **Add Sample Transactions**: Edit `Bank_Transactions.md` and add real transactions
2. **Set Realistic Goals**: Edit `Business_Goals.md` with your actual targets
3. **Configure Odoo** (optional): If you use Odoo, set `ODOO_ENABLED=true` and configure credentials
4. **Monitor Logs**: Check `/Logs/audit.jsonl`, `/Logs/watchdog.log`, `/Logs/loop.log` daily
5. **Review Briefings**: Every Monday, read the generated briefing in `/Briefings/`

---

## Monitoring Commands

```bash
# View last 10 audit log entries
tail -10 $VAULT_PATH/Logs/audit.jsonl | jq '.'

# Check Claude API usage this week
cat $VAULT_PATH/Logs/claude-usage.jsonl | jq -s 'map(select(.timestamp > "2026-02-17")) | length, map(.estimated_cost_usd) | add'

# View watchdog status
cat $VAULT_PATH/Logs/watchdog-state.json | jq '.gmail_watcher, .approval_watcher'

# Find bottleneck tasks (>48h)
grep -l 'bottleneck: true' $VAULT_PATH/Done/*.meta.md

# Count actions by type
cat $VAULT_PATH/Logs/audit.jsonl | jq -r '.action' | sort | uniq -c
```

---

## Shutdown Procedure

```bash
# Stop all processes gracefully

# 1. Stop orchestrator (if running in background)
pkill -f "run_orchestrator.py"

# 2. Stop watchdog
pkill -f "watchdog.py"

# 3. Stop watchers
pkill -f "gmail_watcher.py"
pkill -f "approval_watcher.py"

# 4. Verify all stopped
ps aux | grep -E "gmail_watcher|approval_watcher|watchdog|orchestrator"

# 5. Clean up PID files
rm /tmp/gmail_watcher.pid /tmp/approval_watcher.pid
```

---

**Phase 3 Gold Tier is now operational!** 🎉

Check `/Briefings/` every Monday for your CEO briefing.
