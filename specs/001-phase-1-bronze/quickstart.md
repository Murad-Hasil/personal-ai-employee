# Quickstart: Phase 1 — Bronze Tier (Foundation)

**Branch**: `001-phase-1-bronze` | **Date**: 2026-02-19
**Time to complete**: ~30 minutes end-to-end

---

## Prerequisites

Before starting, verify these are available on your machine:

```bash
# Check uv is installed
uv --version          # Should print uv 0.x.x

# Check Python 3.12+ is available via uv
uv python list        # Should include 3.12.x

# Check ANTHROPIC_API_KEY is set
echo $ANTHROPIC_API_KEY   # Should print sk-ant-...
```

If `uv` is not installed:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## Step 1: Configure Environment

```bash
cd /home/brownie/projects/personal-ai-employee/phase-1-bronze

# Copy the example env file
cp .env.example .env

# Edit .env — fill in your real values
nano .env
```

Required values in `.env`:

```bash
VAULT_PATH=/absolute/path/to/AI_Employee_Vault
DROP_FOLDER_PATH=/absolute/path/to/drop-folder
ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE
DRY_RUN=false
```

---

## Step 2: Initialize Python Environment

```bash
cd /home/brownie/projects/personal-ai-employee/phase-1-bronze

# Initialize uv project (if not already done)
uv init --python 3.12

# Install dependencies
uv sync
```

---

## Step 3: Initialize the Vault

```bash
# Run vault setup (idempotent — safe to run multiple times)
uv run python orchestrator/vault_setup.py
```

**Expected output**:
```
[INFO] Creating vault folder: Inbox/         ✓
[INFO] Creating vault folder: Needs_Action/  ✓
[INFO] Creating vault folder: Plans/         ✓
[INFO] Creating vault folder: Approved/      ✓
[INFO] Creating vault folder: Rejected/      ✓
[INFO] Creating vault folder: Done/          ✓
[INFO] Creating vault folder: Logs/          ✓
[INFO] Creating vault folder: Accounting/    ✓
[INFO] Creating vault folder: Briefings/     ✓
[INFO] Creating Dashboard.md                 ✓
[INFO] Creating Company_Handbook.md          ✓
[INFO] Creating Business_Goals.md            ✓
[INFO] Vault initialization complete.
```

**Verify**:
```bash
ls $VAULT_PATH
# Should show: Inbox Needs_Action Plans Approved Rejected Done Logs Accounting Briefings Dashboard.md Company_Handbook.md Business_Goals.md
```

---

## Step 4: Start the File System Sentinel

Open a **separate terminal** and run:

```bash
cd /home/brownie/projects/personal-ai-employee/phase-1-bronze
uv run python sentinels/file_system_sentinel.py
```

**Expected output**:
```
[INFO] file_system_sentinel | STEP: init | FILE: none | MSG: Drop folder verified at /path/to/drop-folder
[INFO] file_system_sentinel | STEP: watch | FILE: none | MSG: Watching /path/to/drop-folder — press Ctrl+C to stop
```

The sentinel now runs in the foreground watching the drop folder.

---

## Step 5: Manual Loop Test (Ralph Wiggum Proof-of-Concept)

In a **third terminal**, run the loop test:

```bash
# 1. Create a test task file
cat > /tmp/test_task.md << 'EOF'
# Test Task

This is a test task for the Personal AI Employee Phase 1 loop verification.

Please acknowledge receipt, summarize what you see, and confirm this can be filed to Done.
EOF

# 2. Drop it into the monitored drop folder
cp /tmp/test_task.md $DROP_FOLDER_PATH/test_task.md
```

**In the Sentinel terminal, you should see**:
```
[INFO] file_system_sentinel | STEP: watch | FILE: test_task.md | MSG: file received, moved to Needs_Action/
```

**Verify file is in Needs_Action/**:
```bash
ls $VAULT_PATH/Needs_Action/
# Should show: test_task.md  test_task.md.meta.md
```

**Now run the orchestrator loop (single on-demand execution)**:
```bash
uv run python orchestrator/orchestrator.py
```

**Expected output**:
```
[INFO] orchestrator | STEP: watch  | FILE: none         | MSG: 1 pending task found
[INFO] orchestrator | STEP: read   | FILE: test_task.md | MSG: task loaded, 312 bytes
[INFO] orchestrator | STEP: decide | FILE: test_task.md | MSG: decision=move_to_done confidence=high
[INFO] orchestrator | STEP: act    | FILE: test_task.md | MSG: moved to Done/
[INFO] orchestrator | STEP: write  | FILE: dashboard    | MSG: Dashboard.md updated (pending=0, done=1)
```

**Verify loop completed successfully**:
```bash
# File moved to Done/
ls $VAULT_PATH/Done/
# Should show: test_task.md  test_task.md.meta.md

# Dashboard updated
cat $VAULT_PATH/Dashboard.md | grep "Pending Tasks"
# Should show: | Pending Tasks | 0 |

# Check Claude wrote an outcome note
tail -20 $VAULT_PATH/Done/test_task.md
# Should show the "## AI Employee Outcome" section written by Claude
```

---

## Step 6: Verify Logs

```bash
# Watcher log
cat $VAULT_PATH/Logs/watcher.log

# Loop log
cat $VAULT_PATH/Logs/loop.log
```

Both files should show clean `[INFO]` entries with no `[ERROR]` lines.

---

## Dry-Run Mode

To test the loop without moving any files or modifying Dashboard.md:

```bash
DRY_RUN=true uv run python orchestrator/orchestrator.py
```

Dry-run mode prints what WOULD happen but makes no vault changes.

---

## Troubleshooting

| Problem | Check |
|---------|-------|
| `ANTHROPIC_API_KEY` not set error | Verify `.env` is in `phase-1-bronze/` and is loaded |
| File appears in `Needs_Action/` but has no sidecar | Sentinel missed the `on_closed` event — restart sentinel |
| Loop exits with "malformed JSON" | Claude returned prose — check `prompts/system.md` instructions |
| Dashboard.md not updated | Check `Logs/loop.log` for write errors; verify `VAULT_PATH` is set |
| Drop folder not found | Sentinel auto-creates it; check `DROP_FOLDER_PATH` env var |
