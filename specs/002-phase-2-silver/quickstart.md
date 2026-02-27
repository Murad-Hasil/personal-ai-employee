# Quickstart: Phase 2 — Silver Tier (Functional Assistant)

**Branch**: `002-phase-2-silver` | **Date**: 2026-02-19
**Prerequisites**: Phase 1 complete, vault initialized, `ANTHROPIC_API_KEY` set in `phase-1-bronze/.env`

---

## One-Time Setup

### 1. Initialize Phase 2 Python environment

```bash
cd phase-2-silver
uv init --python 3.12
uv python pin 3.12
uv add anthropic watchdog python-dotenv \
    google-api-python-client google-auth-oauthlib google-auth-httplib2
uv add --dev pytest
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env with real values:
```

```bash
# .env
VAULT_PATH=/absolute/path/to/AI_Employee_Vault
DROP_FOLDER_PATH=/absolute/path/to/drop-folder
ANTHROPIC_API_KEY=sk-ant-YOUR_REAL_KEY_HERE
GOOGLE_CREDENTIALS_PATH=/absolute/path/to/gcp-oauth.keys.json
GOOGLE_TOKEN_PATH=/absolute/path/to/gmail-token.json
GMAIL_POLL_INTERVAL=60
DRY_RUN=false
```

### 3. Authenticate Gmail (one-time browser flow)

Run the watcher once to trigger the OAuth consent flow:

```bash
uv run python gmail_watcher.py --auth-only
```

This opens a browser window. Log in with your Gmail account, grant the requested
permissions, and the token is saved to `GOOGLE_TOKEN_PATH`. Subsequent runs use the
saved token automatically.

### 4. Security: gitignore credential files

```bash
# Verify both credential files are gitignored:
git check-ignore -v gcp-oauth.keys.json
git check-ignore -v gmail-token.json
# Both should show: .gitignore:N:pattern  <filename>
# If not: echo "gcp-oauth.keys.json" >> .gitignore && echo "gmail-token.json" >> .gitignore
```

---

## Running Phase 2 Components

### Component A: Gmail Watcher (Sentinel — keeps running)

```bash
cd phase-2-silver
uv run python gmail_watcher.py
```

**What it does**: Polls Gmail every 60 seconds for Important+Unread emails.
Converts each new email to an `email-*.md` action file in `/Needs_Action/`.

**Expected output**:
```
[INFO] gmail_watcher | STEP: init | FILE: none | MSG: Gmail service authenticated
[INFO] gmail_watcher | STEP: watch | FILE: none | MSG: polling Gmail (interval=60s) — Ctrl+C to stop
[INFO] gmail_watcher | STEP: found | FILE: email-alice-meeting.md | MSG: new email processed
```

---

### Component B: Approval Watcher (Sentinel — keeps running)

```bash
cd phase-2-silver
uv run python approval_watcher.py
```

**What it does**: Watches `/Approved/` and `/Rejected/` for file moves (human approval).
Writes approval signals to `/Logs/approval-signals.log`.

**Expected output**:
```
[INFO] approval_watcher | STEP: init | FILE: none | MSG: watching Approved/ and Rejected/
[INFO] approval_watcher | STEP: signal | FILE: APPROVAL_send_email_email-alice.md | MSG: APPROVED
```

---

### Component C: Orchestrator (On-demand — run once per cycle)

```bash
cd phase-2-silver
uv run python run_orchestrator.py
```

**What it does**: Runs one Ralph Wiggum loop cycle:
1. Watch → reads first pending task from `Needs_Action/`
2. Read → loads task content
3. Decide → calls Planning skill (writes PLAN file) + Brain (action decision)
4. Gate → checks HITL; writes ApprovalRequest if sensitive
5. Act → executes approved action via Gmail send tool
6. Write → updates `Dashboard.md`

**Dry-run mode** (no vault changes, no API calls):
```bash
DRY_RUN=true uv run python run_orchestrator.py
```

---

## Manual End-to-End Test Scenario

### Scenario 1: Gmail Email → Plan → Approval → Send

**Step 1**: Mark a real email as "Important" in your Gmail inbox (or it already has the marker).

**Step 2**: Start the Gmail Watcher and wait up to 60 seconds:
```bash
uv run python gmail_watcher.py &
```

**Step 3**: Verify action file appears:
```bash
ls AI_Employee_Vault/Needs_Action/email-*.md
cat AI_Employee_Vault/Needs_Action/email-alice-*.md
```
Expected: file with correct YAML front-matter (sender, subject, received_at, gmail_message_id).

**Step 4**: Run the orchestrator to generate a plan:
```bash
uv run python run_orchestrator.py
```

**Step 5**: Verify plan file appears:
```bash
ls AI_Employee_Vault/Plans/PLAN_email-alice-*.md
```
Expected: plan file with task_summary, steps, sensitive_actions, confidence rating.

**Step 6**: If `requires_hitl: true`, verify approval request appears:
```bash
ls AI_Employee_Vault/Needs_Action/APPROVAL_send_email_email-alice-*.md
```

**Step 7**: Approve the action by moving the file in your OS file manager or Obsidian:
```
Needs_Action/APPROVAL_send_email_email-alice-*.md → Approved/
```

**Step 8**: Run the orchestrator again to execute the approved action:
```bash
uv run python run_orchestrator.py
```

**Step 9**: Verify completion:
```bash
ls AI_Employee_Vault/Done/APPROVAL_send_email_email-alice-*.md
grep "Send Confirmation" AI_Employee_Vault/Done/APPROVAL_send_email_email-alice-*.md
```

**Step 10**: Verify Dashboard update:
```bash
cat AI_Employee_Vault/Dashboard.md
```

---

### Scenario 2: Deduplication Test

**Step 1**: Send the same email twice (or re-run the watcher with the same email in inbox):
```bash
uv run python gmail_watcher.py &
sleep 70  # wait for two poll cycles
ls AI_Employee_Vault/Needs_Action/email-*.md | wc -l
```
Expected: `1` (not 2) — deduplication working correctly.

**Step 2**: Verify registry:
```bash
cat AI_Employee_Vault/Logs/gmail-processed.log | sort -u | wc -l
```
Expected: matches the number of unique emails processed.

---

### Scenario 3: Rejection Test

**Step 1**: Create an approval request (run orchestrator on an email task).

**Step 2**: Move the approval request to `Rejected/` instead of `Approved/`:
```
Needs_Action/APPROVAL_send_email_*.md → Rejected/
```

**Step 3**: Run the orchestrator:
```bash
uv run python run_orchestrator.py
```

**Step 4**: Verify:
- File stays in `Rejected/` (not moved to Done/)
- No email was sent
- Log entry in `/Logs/loop.log` with `[INFO] ... MSG: action cancelled by rejection`

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `RefreshError: Token has been expired or revoked` | OAuth token expired beyond refresh | Re-run `gmail_watcher.py --auth-only` |
| `HttpError 403: Access Not Configured` | Gmail API not enabled in GCP project | Enable Gmail API in Google Cloud Console |
| `EnvironmentError: GOOGLE_CREDENTIALS_PATH not set` | `.env` not configured | Copy `.env.example` to `.env` and fill in values |
| `No plan file created` | Claude API error during planning | Check `ANTHROPIC_API_KEY` in `.env`; check `/Logs/loop.log` |
| `Duplicate email files in Needs_Action/` | `gmail-processed.log` missing or corrupted | Check if log file exists; restart watcher to rebuild set |
| `Approval file not detected` | `approval_watcher.py` not running | Start `approval_watcher.py` before running orchestrator |
