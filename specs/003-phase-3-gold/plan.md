# Implementation Plan: Phase 3 — Gold Tier (Autonomous Employee)

**Branch**: `003-phase-3-gold` | **Date**: 2026-02-20 | **Spec**: [spec.md](./spec.md)  
**Input**: Feature specification from `/specs/003-phase-3-gold/spec.md`

---

## Summary

Phase 3 transforms the Personal AI Employee from a reactive assistant (Phase 2) into a proactive autonomous business partner. It introduces:

1. **Business Intelligence**: Revenue tracking via Business_Goals.md and Bank_Transactions.md
2. **Proactive Reporting**: Monday Morning CEO Briefing with revenue, velocity, bottlenecks, cost optimization
3. **Accounting Integration**: Odoo Community sync via odoo-mcp (optional)
4. **Enhanced Loop**: File-movement completion strategy (no partial task processing)
5. **System Reliability**: Watchdog process for auto-restarting crashed sentinels
6. **Audit & Transparency**: JSON Lines audit logging for all external actions

**Technical Approach**: Extend Phase 2's Four-Layer Architecture (Brain/Memory/Senses/Hands) with business intelligence modules in `/phase-3-gold` folder. All data remains in local Obsidian vault. No cloud dependencies. All new logic is additive (Phase 2 code untouched).

---

## Technical Context

**Language/Version**: Python 3.12 (pinned via `uv python pin 3.12`)  
**Primary Dependencies**:
- `anthropic>=0.83.0` (Claude API client)
- `python-frontmatter>=1.0.0` (YAML + Markdown parsing)
- `pandas>=2.0.0` (Markdown table parsing)
- `watchdog>=6.0.0` (File system monitoring - Phase 2 dependency)
- `psutil>=5.9.0` (Process monitoring for watchdog)
- `python-dotenv>=1.2.1` (Environment variables)
- All Phase 2 dependencies (google-api-python-client, google-auth-* for Gmail)

**Storage**: Local Obsidian vault (`/AI_Employee_Vault`) — Markdown files with YAML front-matter  
**Testing**: pytest (Phase 2 framework, extend with Phase 3 test cases)  
**Target Platform**: Linux/WSL2 (primary), macOS (secondary)  
**Project Type**: Single codebase (Python CLI/daemon processes)  
**Performance Goals**:
- CEO briefing generation: <30 seconds for 100 tasks/week
- Revenue calculation: <1 second for 1000 transactions
- Watchdog health check: <5 seconds per cycle (60s interval)
- Audit log parsing: <10 seconds for 100MB JSONL file

**Constraints**:
- All modules ≤200 lines per file (constitution limit)
- No cloud storage (local-first architecture)
- HITL gate preserved for sensitive actions
- Backward compatible with Phase 2 (no breaking changes)
- Odoo integration optional (graceful degradation)

**Scale/Scope**:
- Business tracking: up to 10,000 transactions/year
- CEO briefings: 52 per year (one per week)
- Task velocity: 500+ tasks/quarter
- Claude API: ~1,000 calls/week (cost tracking)
- Audit log: ~10,000 actions/month (1GB/year with rotation)

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Four-Layer Architecture ✅ PASS

- **Brain (Claude)**: Business intelligence reasoning in `ceo_briefing.py`, `business_intelligence.py`
- **Memory (Vault)**: All data in Markdown files (Business_Goals.md, Bank_Transactions.md, BRIEFING_*.md)
- **Senses (Watchers)**: Phase 2 watchers extended with PID file writes; watchdog.py monitors
- **Hands (MCP)**: Odoo sync via odoo-mcp; email sends via Phase 2 gmail_tool.py

**Validation**: No decision logic in watchdog.py (monitors only). All reasoning in Claude prompts or Python business_intelligence modules.

---

### II. Local-First Data Sovereignty ✅ PASS

- All business goals, transactions, briefings stored in local vault
- No cloud APIs for storage (only Claude API for reasoning, Gmail API for email, optional Odoo for accounting)
- Vault remains authoritative source of truth

**Validation**: No S3, Dropbox, cloud databases. Odoo is local or on-premises only.

---

### III. Secrets Hygiene ✅ PASS

- All credentials in `.env` (ANTHROPIC_API_KEY, ODOO_URL, ODOO_PASSWORD, etc.)
- `.env` gitignored in Phase 2 (inherited)
- No secrets in Markdown files or vault
- Environment variable lookups only (`os.getenv()`)

**Validation**: grep -r "sk-ant-" phase-3-gold/ returns no results. grep -r "password" phase-3-gold/*.py returns only os.getenv() calls.

---

### IV. Human-in-the-Loop (HITL) Safety Gate ✅ PASS

- Phase 3 does NOT bypass HITL gate
- Email sends still require approval (Phase 2 flow unchanged)
- Odoo sync is non-destructive (creates journal entries, doesn't delete)
- CEO briefing generation is read-only (no external side effects)

**Validation**: No new sensitive actions bypass HITL. Odoo sync could be considered sensitive but is optional (ODOO_ENABLED=false default).

**Recommendation**: Add HITL gate for Odoo sync in future if ODOO_ENABLED=true and transaction amount > $threshold.

---

### V. Modular Agent Skills ✅ PASS

Phase 3 introduces 6 new modular skills:

1. `business_intelligence.py` — Load goals/transactions, calculate revenue status
2. `ceo_briefing.py` — Generate Monday briefing (single responsibility)
3. `odoo_sync.py` — Sync transactions to Odoo (optional skill)
4. `enhanced_loop.py` — File-movement orchestrator loop (extends Phase 2 orchestrator)
5. `watchdog.py` — Sentinel process monitoring (standalone daemon)
6. `audit_logger.py` — Structured logging (utility module)

All modules ≤200 lines. Each has single purpose. No shared mutable state.

**Validation**: Each module can be imported and tested in isolation. Unit tests can mock vault and external APIs.

---

### VI. Ralph Wiggum Autonomous Loop ✅ PASS (Enhanced)

Phase 3 extends the loop with file-movement completion:

1. **Watch**: Detect tasks in /Needs_Action (Phase 2)
2. **Read**: Load task content (Phase 2)
3. **Plan**: Generate PLAN_*.md (Phase 2)
4. **Decide**: Call brain with business context (Phase 3 enhancement: includes revenue data)
5. **Gate**: HITL approval for sensitive actions (Phase 2, unchanged)
6. **Act**: Execute action (Phase 2, extended with Odoo sync)
7. **Write**: Update Dashboard + generate briefing if Monday (Phase 3 enhancement)

**Phase 3 Enhancement**: Task processing loops until file moves to /Done (no exit mid-task).

**Validation**: Loop state machine in `enhanced_loop.py` tracks task through PENDING → COMPLETED. No partial processing.

---

### Phase 1 & Phase 2 Compatibility ✅ PASS

- Phase 3 code isolated in `/phase-3-gold` directory
- Phase 2 code untouched (phase-2-silver/ remains pristine)
- Vault structure extended (Business_Goals.md, Bank_Transactions.md added) but Phase 2 files unchanged
- Phase 2 orchestrator continues to work if Phase 3 modules not invoked

**Migration Path**: Phase 2 → Phase 3 is additive. No breaking changes.

---

**Constitution Gate Result**: ✅ ALL CHECKS PASSED

**Approval to proceed**: Research (Phase 0), Design (Phase 1), Planning (Phase 2) complete.

---

## Project Structure

### Documentation (this feature)

```text
specs/003-phase-3-gold/
├── spec.md              # Feature specification (/sp.specify output)
├── plan.md              # This file (/sp.plan output)
├── research.md          # Technical decisions and research findings
├── data-model.md        # Entity schemas and relationships
├── quickstart.md        # Setup and running guide
├── contracts/           # API and file schema contracts
│   ├── file-schemas.md
│   └── module-interfaces.md
└── checklists/          # Quality validation checklists
    └── requirements.md
```

### Source Code (repository root)

```text
/home/brownie/projects/personal-ai-employee/
├── phase-3-gold/                      # NEW: Phase 3 implementation
│   ├── pyproject.toml                 # UV project config
│   ├── .python-version                # Python 3.12
│   ├── .env.example                   # Environment template (extends Phase 2)
│   ├── .env                           # Real credentials (gitignored)
│   ├── .gitignore                     # Ignore .env, .venv/, __pycache__/
│   ├── run_orchestrator.py            # Entry point (extends Phase 2 orchestrator)
│   ├── watchdog.py                    # Entry point for watchdog daemon
│   ├── orchestrator/                  # Business logic modules
│   │   ├── __init__.py
│   │   ├── business_intelligence.py   # Revenue tracking (≤200 lines)
│   │   ├── ceo_briefing.py            # Monday briefing generator (≤200 lines)
│   │   ├── odoo_sync.py               # Odoo integration (≤200 lines)
│   │   ├── enhanced_loop.py           # File-movement orchestrator (≤200 lines)
│   │   ├── audit_logger.py            # JSON Lines logging (≤200 lines)
│   │   └── prompts/
│   │       ├── business_context.md    # Prompt for revenue-aware brain
│   │       └── briefing_generation.md # Prompt for CEO briefing generation
│   └── sentinels/                     # (No new sentinels — Phase 2 watchers reused)
│       └── __init__.py
├── phase-2-silver/                    # Phase 2 code (UNTOUCHED)
│   └── ... (existing Phase 2 files)
└── AI_Employee_Vault/                 # Obsidian vault (EXTENDED)
    ├── Business_Goals.md              # NEW: Revenue targets
    ├── Bank_Transactions.md           # NEW: Transaction log
    ├── Briefings/                     # NEW: CEO briefings
    │   └── BRIEFING_YYYY-MM-DD.md
    ├── Logs/                          # Extended with new logs
    │   ├── claude-usage.jsonl         # NEW: Token usage tracking
    │   ├── audit.jsonl                # NEW: Action audit log
    │   └── watchdog-state.json        # NEW: Watchdog state
    └── ... (existing Phase 2 folders)
```

---

## Design Decisions

### 1. Business Intelligence File Schema

**Decision**: YAML front-matter + Markdown body for Business_Goals.md and Bank_Transactions.md

**Rationale** (from research.md R1):
- Obsidian-native format (YAML front-matter supported)
- Human-editable in Obsidian UI
- Machine-parseable with `python-frontmatter` and `pandas`
- Follows Phase 2 convention (task files use YAML)

**Alternatives Rejected**:
- Pure JSON: Not human-readable in Obsidian
- CSV: No metadata support, poor for complex fields
- Custom DSL: Unnecessary complexity

**Trade-offs**:
- Pro: Seamless Obsidian integration
- Pro: Can hand-edit transactions in Obsidian
- Con: Markdown table parsing slightly slower than CSV (negligible for <1000 rows)

---

### 2. Revenue Progress Calculation

**Decision**: Pro-rata time comparison with three-tier tolerance bands (on-track/at-risk/behind)

**Rationale** (from research.md R2):
- Industry-standard financial tracking methodology
- Three-tier system provides actionable signals
- Tolerance bands prevent false alarms from minor fluctuations

**Algorithm**:
```python
expected_pct = (elapsed_days / total_days) * 100
actual_pct = (actual_revenue / target) * 100
variance_pct = actual_pct - expected_pct

if variance_pct >= -10:  status = "on-track"
elif variance_pct >= -25: status = "at-risk"
else:                     status = "behind"
```

**Edge Cases**:
- Target = 0: Always "on-track" (no target set)
- current_date < start_date: "pending" status
- current_date > end_date: "overdue" status

---

### 3. CEO Briefing Scheduling

**Decision**: Time-window check (not cron-based)

**Rationale** (from research.md R3):
- Self-contained: No external scheduler dependencies
- Idempotent: Runs safely on every orchestrator invocation
- Flexible: First run after Monday 8 AM triggers generation

**Implementation**:
```python
def should_generate_briefing(now: datetime, vault_path: Path) -> bool:
    if now.weekday() != 0:  return False  # Not Monday
    if now.hour < 8:        return False  # Before 8 AM
    
    week_start = now.date() - timedelta(days=now.weekday())
    briefing_file = vault_path / f"Briefings/BRIEFING_{week_start}.md"
    return not briefing_file.exists()
```

**Alternatives Rejected**:
- Systemd timer: Requires root, not cross-platform
- `schedule` library: Requires long-running process

---

### 4. Task Velocity Tracking

**Decision**: Metadata-based duration tracking with .meta.md sidecars

**Rationale** (from research.md R4):
- Metadata sidecars already exist in Phase 2 (no schema change)
- Authoritative timestamps (written by orchestrator)
- 48-hour bottleneck threshold from spec acceptance criteria

**New Fields** (Phase 3 extension to .meta.md):
```yaml
duration_hours: 28.5  # (moved_to_done_at - created_at) / 3600
bottleneck: false     # true if duration_hours > 48
```

**Trade-offs**:
- Pro: Backward compatible with Phase 2
- Pro: No database needed (metadata in files)
- Con: Parsing 500+ .meta.md files takes ~2 seconds (acceptable for weekly briefing)

---

### 5. Claude API Cost Tracking

**Decision**: Decorator pattern with token counter middleware

**Rationale** (from research.md R5):
- Non-invasive: Wraps existing `anthropic.messages.create()` calls
- Automatic: No manual logging needed
- JSON Lines format: Easy to parse and aggregate

**Implementation**:
```python
@track_claude_usage
def reason(task_content: str, plan: dict) -> dict:
    response = client.messages.create(...)
    # Decorator logs to claude-usage.jsonl
    return response
```

**Cost Calculation**:
```python
input_cost = (input_tokens / 1_000_000) * 3.00   # Sonnet 4.5
output_cost = (output_tokens / 1_000_000) * 15.00
estimated_cost_usd = input_cost + output_cost
```

---

### 6. Odoo Integration Strategy

**Decision**: Use odoo-mcp MCP server (not custom JSON-RPC client)

**Rationale** (from research.md R6):
- odoo-mcp is battle-tested community package
- MCP abstraction handles auth, session management, retries
- Claude can reason about Odoo validation errors
- Graceful degradation: ODOO_ENABLED=false skips sync

**Alternative Rejected**: Direct `xmlrpc.client` (complex session management, no error handling)

**Trade-offs**:
- Pro: No reinventing wheel
- Pro: Claude can assist with error resolution
- Con: Dependency on MCP server availability (mitigated: optional feature)

---

### 7. Enhanced Loop State Machine

**Decision**: Explicit state transitions with retry-until-success strategy

**Rationale** (from research.md R7):
- Explicit states aid debugging (log shows exact stuck point)
- Retry logic handles transient errors
- 24-hour approval timeout prevents infinite waits

**States**:
```
PENDING → PLANNING → PLANNED → DECIDING → AWAITING_APPROVAL → APPROVED → ACTING → COMPLETED
                                                ↓
                                          RETRYING (max 3 attempts)
                                                ↓
                                            FAILED
```

**Retry Logic**:
- Max 3 retries with exponential backoff: 10s, 20s, 40s
- After max retries: transition to FAILED, log ERROR, pick next task

---

### 8. Watchdog PID Monitoring

**Decision**: PID files + /proc check with SIGTERM/SIGKILL restart

**Rationale** (from research.md R8):
- PID files are standard Unix pattern
- /proc check reliable (zombie processes have /proc entry but are dead)
- SIGTERM before SIGKILL is graceful

**Health Check**:
```python
def is_alive(self) -> bool:
    if not self.pid_file.exists(): return False
    pid = int(self.pid_file.read_text())
    return Path(f"/proc/{pid}").exists()
```

**Crash Loop Detection**:
- Threshold: >5 restarts in 10 minutes
- Action: Disable auto-restart, log CRITICAL

**Alternative Rejected**: `psutil` library (adds dependency; /proc sufficient for Linux/WSL)

---

### 9. Audit Log Format

**Decision**: JSON Lines (JSONL) with fixed schema

**Rationale** (from research.md R9):
- Industry standard (Elasticsearch, Splunk support)
- One JSON object per line (streamable, parallel-parseable)
- Fixed schema enables indexing and compliance reporting

**Schema**:
```json
{
  "timestamp": "ISO 8601 UTC",
  "action": "enum",
  "actor": "claude-orchestrator",
  "target": "resource ID",
  "outcome": "success|failed|pending",
  "error": "optional message",
  "metadata": {"action-specific": "data"}
}
```

**Rotation**: 100MB threshold, keep last 10 archives (1GB total)

---

## Implementation Phases

Phase 3 implementation is organized into 7 sequential phases (T001–T042 tasks in tasks.md, to be generated by `/sp.tasks`).

### Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize `phase-3-gold/` project environment and extend vault structure.

**Key Deliverables**:
- Create `phase-3-gold/` directory with UV Python 3.12 project
- Install dependencies: `anthropic`, `python-frontmatter`, `pandas`, `psutil`
- Create `.env.example` with Phase 3 variables (ODOO_*, WATCHDOG_*)
- Extend `.gitignore` with `.env`, `.venv/`, `__pycache__/`
- Create module directories: `orchestrator/`, `orchestrator/prompts/`, `sentinels/`
- Create vault files: `Business_Goals.md`, `Bank_Transactions.md` (templates)
- Create log files: `claude-usage.jsonl`, `audit.jsonl`, `watchdog-state.json`

**Validation**: `uv run python -c "import anthropic; import frontmatter; import pandas; print('OK')"` passes.

---

### Phase 2: Business Intelligence (US1 - P1 MVP)

**Purpose**: Implement revenue tracking and dashboard integration.

**Dependencies**: Phase 1 complete

**Modules to Create**:
1. `orchestrator/business_intelligence.py` (≤200 lines)
   - `load_business_goals(vault_path)` → dict
   - `load_transactions(vault_path)` → list[dict]
   - `calculate_revenue_status(...)` → dict
   - `update_dashboard_revenue(vault, goals, transactions)` → None

**Integration Point**: Extend Phase 2 `orchestrator.py` WRITE step to call `update_dashboard_revenue()`

**Test Criteria**:
- Create Business_Goals.md with Q1 target $50K
- Add Bank_Transactions.md with $12K revenue
- Run orchestrator
- Verify Dashboard.md shows "Q1 2026: $12,000 / $50,000 (24%) - on-track"

---

### Phase 3: CEO Briefing Generator (US2 - P2)

**Purpose**: Implement Monday Morning CEO Briefing generation.

**Dependencies**: Phase 2 (Business Intelligence) complete

**Modules to Create**:
1. `orchestrator/ceo_briefing.py` (≤200 lines)
   - `should_generate_briefing(now, vault_path)` → bool
   - `get_week_boundaries(date)` → (week_start, week_end)
   - `analyze_revenue(vault_path, week_start, week_end)` → dict
   - `analyze_task_velocity(vault_path, week_start, week_end)` → dict
   - `analyze_weekly_costs(vault_path, week_start, week_end)` → dict
   - `generate_briefing(vault, week_start)` → Path

2. `orchestrator/prompts/briefing_generation.md`
   - Claude system prompt for briefing generation
   - Instructs Claude to format output as Markdown with specific sections

**Integration Point**: Extend Phase 2 `orchestrator.py` WRITE step to check `should_generate_briefing()` and call `generate_briefing()` if true

**Test Criteria**:
- Set system clock to Monday 8:05 AM (or mock datetime)
- Place 10 completed tasks in /Done
- Add Bank_Transactions.md with $5K revenue from previous week
- Run orchestrator
- Verify `/Briefings/BRIEFING_2026-02-17.md` created with all 5 sections

---

### Phase 4: Odoo Integration (US3 - P3 Optional)

**Purpose**: Sync transactions to Odoo Community via odoo-mcp.

**Dependencies**: Phase 1 complete (independent of US1/US2)

**Modules to Create**:
1. `orchestrator/odoo_sync.py` (≤200 lines)
   - `is_odoo_enabled()` → bool
   - `sync_transaction_to_odoo(transaction, vault)` → dict
   - `sync_all_unsynced_transactions(vault)` → dict
   - `ODOO_CREATE_JOURNAL_ENTRY_TOOL` constant (MCP tool schema)

**Integration Point**: Extend Phase 2 `orchestrator.py` WRITE step to call `sync_all_unsynced_transactions()` if `ODOO_ENABLED=true`

**Test Criteria**:
- Start Odoo Community container (docker run --name odoo -p 8069:8069 odoo:15)
- Set ODOO_ENABLED=true in .env
- Add 3 unsynced transactions to Bank_Transactions.md
- Run orchestrator
- Verify 3 journal entries appear in Odoo accounting ledger
- Verify transactions marked `Synced to Odoo=true` with Odoo Entry IDs

**Graceful Degradation**: If ODOO_ENABLED=false, sync is skipped (no errors)

---

### Phase 5: Enhanced Loop (US4 - P1 MVP)

**Purpose**: Implement file-movement completion strategy (no partial processing).

**Dependencies**: Phase 1 complete

**Modules to Create**:
1. `orchestrator/enhanced_loop.py` (≤200 lines)
   - `class TaskStateMachine` with states PENDING → COMPLETED
   - `run_enhanced_loop(vault)` → None
   - Retry logic: max 3 attempts, exponential backoff
   - Approval polling: 30-second interval, 24-hour timeout

**Integration Point**: Replace Phase 2 `orchestrator.py` main loop with `run_enhanced_loop()`

**Test Criteria**:
- Place `email-test.md` in /Needs_Action
- Run orchestrator
- Manually kill process mid-loop (during PLAN step)
- Restart orchestrator
- Verify task resumes from PLAN (not restarted from PENDING)
- Verify task eventually moves to /Done (loop doesn't exit mid-task)

---

### Phase 6: Watchdog Process (US5 - P2)

**Purpose**: Monitor and auto-restart crashed Gmail/Approval watchers.

**Dependencies**: Phase 1 complete; Phase 2 watchers must write PID files

**Modules to Create**:
1. `watchdog.py` (top-level, ≤200 lines)
   - `class SentinelMonitor` with health check and restart logic
   - `load_watchdog_state()` / `save_watchdog_state()`
   - `run_watchdog_loop()` (60-second check interval)
   - Crash loop detection (>5 restarts in 10 minutes)

**Phase 2 Modifications** (extend, don't replace):
- `phase-2-silver/sentinels/gmail_watcher_sentinel.py`: Add PID file write on startup
- `phase-2-silver/sentinels/approval_watcher_sentinel.py`: Add PID file write on startup

**Integration Point**: Standalone daemon (no orchestrator integration)

**Test Criteria**:
- Start watchdog: `uv run python watchdog.py &`
- Start Gmail watcher: `uv run python ../phase-2-silver/gmail_watcher.py &`
- Manually kill Gmail watcher: `kill -9 <PID>`
- Wait 60 seconds
- Verify watchdog detects crash and restarts Gmail watcher
- Verify `watchdog-state.json` shows restart_count=1

---

### Phase 7: Audit Logging (US6 - P3)

**Purpose**: Structured JSON Lines logging for all external actions.

**Dependencies**: Phase 1 complete

**Modules to Create**:
1. `orchestrator/audit_logger.py` (≤200 lines)
   - `class AuditLogger` with `log()` method
   - `rotate_if_needed()` (100MB threshold)
   - `track_claude_usage()` decorator

**Integration Points** (multiple):
- Phase 2 `gmail_tool.py`: Wrap `send_email_reply()` to log `send_email` action
- Phase 4 `odoo_sync.py`: Log `odoo_journal_entry` action
- Phase 2 `vault.py`: Log `complete_task` action when task moves to /Done
- Phase 3 `ceo_briefing.py`: Log `generate_briefing` action
- Phase 6 `watchdog.py`: Log `watchdog_restart` action

**Test Criteria**:
- Enable audit logging: `AUDIT_ENABLED=true` in .env
- Run orchestrator with email task
- Approve and send email
- Verify `audit.jsonl` contains `send_email` entry with metadata
- Parse with `jq`: `cat audit.jsonl | jq '.action'` shows all action types

---

### Phase 8: Integration Tests + Polish

**Purpose**: End-to-end validation, security scans, line count enforcement.

**Test Scenarios**:
1. **Business Tracking**: Create goals, add transactions, verify Dashboard
2. **CEO Briefing**: Mock Monday 8 AM, verify briefing generated
3. **Odoo Sync**: Start Odoo, sync transactions, verify journal entries
4. **Enhanced Loop**: Test retry logic, approval timeout, task completion
5. **Watchdog**: Crash watcher, verify auto-restart
6. **Audit Log**: Verify all actions logged, test log rotation

**Security Scans**:
- `grep -r "sk-ant-" phase-3-gold/` → no results
- `grep -r "password" phase-3-gold/ | grep -v "os.getenv"` → no results
- `git check-ignore -v .env gcp-oauth.keys.json gmail-token.json` → all gitignored

**Line Count Enforcement**:
- `wc -l phase-3-gold/orchestrator/*.py` → all ≤200 lines
- `wc -l phase-3-gold/watchdog.py` → ≤200 lines

---

## Architecture Diagrams

### System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                      Phase 3 Gold Tier                          │
│                   (Autonomous Employee)                          │
└─────────────────────────────────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
   ┌────▼────┐           ┌─────▼──────┐       ┌──────▼─────┐
   │ Watchdog│           │ Orchestrator│       │  Watchers  │
   │ Process │           │  (Enhanced) │       │ (Phase 2)  │
   └────┬────┘           └─────┬──────┘       └──────┬─────┘
        │                      │                      │
        │ Monitors             │ Orchestrates         │ Observe
        │                      │                      │
   ┌────▼────┐           ┌─────▼──────┐       ┌──────▼─────┐
   │Gmail    │           │   Claude   │       │   Gmail    │
   │Watcher  │◄──────────┤   Brain    │       │   API      │
   │         │           │            │       │            │
   └─────────┘           └─────┬──────┘       └────────────┘
   ┌─────────┐                 │
   │Approval │                 │ Reads/Writes
   │Watcher  │                 │
   └─────────┘           ┌─────▼──────────────────────────┐
                         │    Obsidian Vault (Memory)     │
                         │                                │
                         │ • Business_Goals.md            │
                         │ • Bank_Transactions.md         │
                         │ • /Briefings/BRIEFING_*.md     │
                         │ • /Logs/audit.jsonl            │
                         │ • /Logs/claude-usage.jsonl     │
                         │ • /Logs/watchdog-state.json    │
                         └────────────────────────────────┘
```

---

### Data Flow: Revenue Tracking

```
Business_Goals.md                    Bank_Transactions.md
       │                                    │
       │ (read quarterly/annual targets)   │ (read transactions)
       │                                    │
       ├────────────────────┬───────────────┤
                            │
                   ┌────────▼────────┐
                   │  Business       │
                   │  Intelligence   │
                   │  Module         │
                   └────────┬────────┘
                            │
           ┌────────────────┼────────────────┐
           │                │                │
    Calculate         Calculate         Calculate
    Q1 Progress      Annual Progress   Status
    ($12K/$50K=24%) ($12K/$200K=6%)    (on-track/at-risk/behind)
           │                │                │
           └────────────────┼────────────────┘
                            │
                   ┌────────▼────────┐
                   │  Dashboard.md   │
                   │  (updated)      │
                   └─────────────────┘
```

---

### Data Flow: CEO Briefing Generation

```
Every Monday 8 AM
       │
       ▼
 ┌─────────────┐
 │ Orchestrator│
 │ WRITE Step  │
 └──────┬──────┘
        │
        │ should_generate_briefing() → true
        │
        ▼
 ┌─────────────────────────────┐
 │  CEO Briefing Generator     │
 └──────┬──────────────────────┘
        │
        ├───► analyze_revenue(week_start, week_end)
        │     • Read Bank_Transactions.md
        │     • Calculate weekly revenue
        │     • Compare to weekly target (quarterly_target / 13 weeks)
        │
        ├───► analyze_task_velocity(week_start, week_end)
        │     • Read /Done/*.meta.md
        │     • Filter by moved_to_done_at in week range
        │     • Calculate avg duration, bottlenecks (>48h)
        │
        ├───► analyze_weekly_costs(week_start, week_end)
        │     • Read /Logs/claude-usage.jsonl
        │     • Sum tokens and costs for week
        │     • Generate recommendations
        │
        └───► generate_briefing(week_start)
              • Combine all analysis into Markdown
              • Write to /Briefings/BRIEFING_2026-02-17.md
              • Log to audit.jsonl (action: generate_briefing)
```

---

### Data Flow: Enhanced Loop (File-Movement Strategy)

```
Start Loop
    │
    ▼
  WATCH: List /Needs_Action/
    │
    ├─► [No tasks] → Exit
    │
    ├─► [Tasks exist] → Pick oldest (by created_at)
    │
    ▼
Create TaskStateMachine (state = PENDING)
    │
    ▼
┌─────────────────────────────────────┐
│   Loop until task.is_terminal       │
│                                     │
│  READ → PLAN → DECIDE → GATE → ACT │
│                                     │
│  State transitions:                 │
│  PENDING → PLANNING → PLANNED       │
│         → DECIDING                  │
│         → AWAITING_APPROVAL         │
│         → APPROVED → ACTING         │
│         → COMPLETED (or FAILED)     │
│                                     │
│  Retry logic:                       │
│  If ACT fails: RETRYING (max 3x)    │
│  If retries exhausted: FAILED       │
│                                     │
│  Approval logic:                    │
│  If AWAITING_APPROVAL:              │
│    Poll every 30s for 24h           │
│    If timeout: move to /Rejected    │
└─────────────────────────────────────┘
    │
    ▼
task.is_terminal == true
    │
    ├─► [COMPLETED] → Move to /Done → Update Dashboard → Pick next task
    │
    └─► [FAILED] → Log ERROR → Leave in /Needs_Action → Pick next task
```

---

### Data Flow: Watchdog Monitoring

```
Watchdog Loop (every 60 seconds)
    │
    ▼
Load watchdog-state.json
    │
    ├─► gmail_watcher: PID 12345
    ├─► approval_watcher: PID 12346
    │
    ▼
For each sentinel:
    │
    ├─► Check /proc/{PID} exists
    │
    ├─► [Exists] → Update last_check → Continue
    │
    └─► [Missing] → Sentinel crashed
           │
           ▼
        Log WARN: "gmail_watcher crashed"
           │
           ▼
        Restart process:
           1. SIGTERM old PID (if zombie)
           2. Spawn new process (subprocess.Popen)
           3. Read new PID from PID file
           4. Update watchdog-state.json
           5. Increment restart_count
           │
           ▼
        Check crash loop:
           │
           ├─► [restart_count < 5 in 10 min] → Continue monitoring
           │
           └─► [restart_count >= 5 in 10 min] → Crash loop detected
                  │
                  ▼
               Set crash_loop_disabled = true
                  │
                  ▼
               Log CRITICAL: "gmail_watcher in crash loop — disabling auto-restart"
                  │
                  ▼
               Stop monitoring this sentinel
```

---

## Risk Analysis

### Risk 1: CEO Briefing Timing Reliability

**Probability**: Medium  
**Impact**: High (defeats purpose of proactive reporting)  
**Mitigation**:
- Time-window check: briefing fires on *first orchestrator run after Monday 8 AM*
- Document cron pattern for users who want scheduled runs: `0 8 * * 1 cd phase-3-gold && uv run python run_orchestrator.py`
- Add "missed briefing" detection: if Wednesday and no briefing for current week, generate retroactively and log WARNING

**Residual Risk**: Low (time-window check is robust)

---

### Risk 2: Odoo Authentication Failures

**Probability**: Medium  
**Impact**: Medium (accounting sync stale)  
**Mitigation**:
- Credential validation on startup (test connection before first sync)
- Cache last successful auth timestamp, re-authenticate if >24 hours old
- Clear error messages with .env troubleshooting steps
- Make Odoo optional (ODOO_ENABLED=false default)

**Residual Risk**: Low (graceful degradation)

---

### Risk 3: Watchdog Crash Loop False Positives

**Probability**: Medium (network blips common)  
**Impact**: Low (manual intervention required)  
**Mitigation**:
- Lenient threshold: 5 restarts in 10 minutes (not 3 in 5)
- Exponential backoff on restarts (1s, 2s, 4s, 8s, 16s)
- Log detailed error messages from crashed process
- Add watchdog reset command: `uv run python -c "from orchestrator.vault import Vault; Vault.reset_watchdog_state()"`

**Residual Risk**: Low (user can manually reset)

---

### Risk 4: Audit Log Growth

**Probability**: Low (typical usage <50 actions/day)  
**Impact**: Low (disk space, minor performance hit)  
**Mitigation**:
- Log rotation at 100MB threshold
- Archive with compression (gzip)
- Document cleanup: delete archives >90 days
- Add audit log size to Dashboard

**Residual Risk**: Very Low (1GB total with rotation)

---

### Risk 5: File Movement Loop Hangs

**Probability**: Medium (user may forget approvals)  
**Impact**: High (orchestrator stuck, no other tasks processed)  
**Mitigation**:
- 24-hour approval timeout (configurable via .env)
- After timeout: move to /Rejected with timeout note
- Dashboard warning: pending approval >12 hours
- Log WARN every 6 hours: "Still awaiting approval for email-xyz.md (14 hours elapsed)"

**Residual Risk**: Medium (require user to check approvals daily)

---

## Performance Considerations

### CEO Briefing Generation (Target: <30s)

**Breakdown**:
- Parse Bank_Transactions.md: <1s (100 rows)
- Read /Done/*.meta.md: ~2s (500 files × 4ms each)
- Parse claude-usage.jsonl: <1s (10,000 lines)
- Claude API call (briefing generation): ~10-15s (4,000 input tokens, 1,500 output tokens)
- Write BRIEFING_*.md: <0.1s
- **Total**: ~14-19s

**Optimization Opportunities**:
- Cache Business_Goals.md in memory (reload only if modified)
- Use multiprocessing to parse .meta.md files in parallel (500 files → 0.5s with 4 cores)
- Pre-aggregate claude-usage.jsonl daily (avoid re-parsing every briefing)

---

### Revenue Calculation (Target: <1s)

**Breakdown**:
- Parse Business_Goals.md YAML: <0.01s
- Parse Bank_Transactions.md table (1000 rows): ~0.3s
- Calculate totals (sum 1000 rows): <0.01s
- Calculate pro-rata status: <0.01s
- **Total**: ~0.32s

**Scales to**: 10,000 transactions in ~3s (acceptable for annual calculation)

---

### Watchdog Health Check (Target: <5s)

**Breakdown**:
- Load watchdog-state.json: <0.01s
- Check /proc/{PID} for 2 sentinels: <0.02s (filesystem stat)
- Restart process (if needed): ~2-3s (spawn + PID file write)
- Save watchdog-state.json: <0.01s
- **Total**: ~0.04s (normal), ~3s (if restart needed)

**Frequency**: Every 60s (negligible CPU usage: <0.1%)

---

## Security Considerations

### Secret Management

**Phase 3 Secrets**:
- `ANTHROPIC_API_KEY` (Phase 2, inherited)
- `ODOO_PASSWORD` (new, optional)

**Storage**: All in `.env` (gitignored)

**Validation**:
```bash
# Verify no secrets in code
grep -r "sk-ant-" phase-3-gold/ --include="*.py"  # Must return no results
grep -r "password" phase-3-gold/ --include="*.py" | grep -v "os.getenv"  # Must return no results

# Verify .env is gitignored
git check-ignore -v .env  # Must show .gitignore:1:.env
```

**Audit**: All secrets loaded via `os.getenv()` only. No hardcoded credentials.

---

### HITL Gate Preservation

**Phase 3 does NOT bypass HITL gate**:
- Email sends: Still require approval (Phase 2 flow unchanged)
- Odoo sync: Non-destructive (creates entries, doesn't delete)
- CEO briefing: Read-only (no external side effects)

**Future Consideration**: Add HITL gate for Odoo sync if `amount > $threshold` (e.g., $10,000).

---

### Audit Log Integrity

**Immutability**: audit.jsonl is append-only. No in-place edits.

**Tamper Detection** (future): Add SHA-256 hash of previous entry to each new entry (blockchain-style).

**Access Control**: audit.jsonl readable by user only (chmod 600).

---

## Testing Strategy

### Unit Tests (pytest)

**Test Files** (to be created in tasks.md):
- `tests/test_business_intelligence.py`
  - Test `calculate_revenue_status()` with edge cases (target=0, future date, etc.)
  - Test `load_business_goals()` with malformed YAML
  - Test `load_transactions()` with duplicate IDs

- `tests/test_ceo_briefing.py`
  - Test `should_generate_briefing()` with different days/times
  - Test `get_week_boundaries()` with edge cases (year boundary, etc.)
  - Test `analyze_task_velocity()` with empty /Done folder

- `tests/test_odoo_sync.py`
  - Mock odoo-mcp responses
  - Test graceful degradation (ODOO_ENABLED=false)
  - Test duplicate sync prevention

- `tests/test_enhanced_loop.py`
  - Test state transitions (PENDING → COMPLETED)
  - Test retry logic (3 attempts, exponential backoff)
  - Test approval timeout (24h)

- `tests/test_watchdog.py`
  - Mock /proc filesystem
  - Test crash detection and restart
  - Test crash loop threshold

- `tests/test_audit_logger.py`
  - Test log entry format
  - Test rotation logic (>100MB)

---

### Integration Tests

**Test Scenarios** (manual or automated):

1. **End-to-End Business Tracking**
   - Create Business_Goals.md with Q1 target $50K
   - Add Bank_Transactions.md with $12K revenue
   - Run orchestrator
   - Assert Dashboard.md contains "Q1 2026: $12,000 / $50,000 (24%) - on-track"

2. **CEO Briefing Generation**
   - Mock Monday 8:05 AM
   - Place 10 completed tasks in /Done
   - Add Bank_Transactions.md with $5K revenue from previous week
   - Run orchestrator
   - Assert `/Briefings/BRIEFING_2026-02-17.md` created with all 5 sections

3. **Odoo Sync**
   - Start Odoo container
   - Set ODOO_ENABLED=true
   - Add 3 unsynced transactions to Bank_Transactions.md
   - Run orchestrator
   - Assert 3 journal entries in Odoo
   - Assert transactions marked Synced=true

4. **Enhanced Loop Retry**
   - Place email task in /Needs_Action
   - Mock Gmail API to return 500 error
   - Run orchestrator
   - Assert 3 retry attempts logged
   - Assert task transitions to FAILED after retries exhausted

5. **Watchdog Auto-Restart**
   - Start watchdog
   - Start Gmail watcher
   - Kill Gmail watcher (kill -9)
   - Wait 60 seconds
   - Assert watchdog restarts Gmail watcher
   - Assert watchdog-state.json shows restart_count=1

6. **Audit Log**
   - Enable AUDIT_ENABLED=true
   - Run orchestrator with email task
   - Approve and send email
   - Assert audit.jsonl contains send_email entry
   - Assert `cat audit.jsonl | jq '.action'` shows all action types

---

## Dependencies & Prerequisites

### Phase 2 Dependencies (Must Be Operational)

- Gmail Watcher: Polls Gmail, creates email-*.md tasks
- Approval Watcher: Monitors Approved/Rejected folders
- Orchestrator: 7-step Ralph Wiggum loop
- HITL Gate: Approval request workflow
- Gmail Tool: Email sending via Gmail API
- Vault: 9 canonical folders initialized

**Validation**:
```bash
# Check Phase 2 processes
ps aux | grep -E "gmail_watcher|approval_watcher"

# Check vault structure
ls AI_Employee_Vault/ | grep -E "Inbox|Needs_Action|Plans|Approved|Rejected|Done|Logs|Accounting|Briefings"

# Check Phase 2 .env
grep -E "VAULT_PATH|ANTHROPIC_API_KEY|GOOGLE" phase-2-silver/.env
```

---

### External Dependencies (Optional)

**Odoo Community** (optional for US3):
- Version: 15+ (tested with 15.0)
- Deployment: Local container or on-premises server
- Authentication: Username/password (stored in .env)
- API: XML-RPC enabled (default)

**Installation** (Docker):
```bash
docker run -d \
  --name odoo \
  -p 8069:8069 \
  -e POSTGRES_USER=odoo \
  -e POSTGRES_PASSWORD=odoo \
  -e POSTGRES_DB=postgres \
  odoo:15
```

**Verification**:
```bash
curl http://localhost:8069
# Should return Odoo login page HTML
```

---

### Python Dependencies (New for Phase 3)

| Package             | Version     | Purpose                           |
|---------------------|-------------|-----------------------------------|
| python-frontmatter  | >=1.0.0     | Parse YAML front-matter           |
| pandas              | >=2.0.0     | Parse Markdown tables             |
| psutil              | >=5.9.0     | Process monitoring (watchdog)     |
| anthropic           | >=0.83.0    | Claude API (Phase 2, inherited)   |
| watchdog            | >=6.0.0     | File monitoring (Phase 2, inherited) |

**Installation**:
```bash
cd phase-3-gold
uv add python-frontmatter pandas psutil
```

---

## Rollout Strategy

### Development Environment

1. **Create Phase 3 branch**: `git checkout -b 003-phase-3-gold`
2. **Initialize project**: Follow quickstart.md Steps 1-3
3. **Implement phases sequentially**: Phases 2-7 (Business Intelligence → Audit Logging)
4. **Run unit tests**: `uv run pytest tests/`
5. **Run integration tests**: Manual test scenarios from quickstart.md
6. **Commit**: `git add phase-3-gold/ AI_Employee_Vault/ && git commit -m "Phase 3 Gold Tier implementation"`

---

### Staging Environment (Recommended)

1. **Clone production vault**: `cp -r AI_Employee_Vault AI_Employee_Vault_Staging`
2. **Configure staging .env**: Point `VAULT_PATH` to staging vault
3. **Set DRY_RUN=true**: Prevent real emails/Odoo writes
4. **Run for 1 week**: Monitor logs, briefings, Dashboard
5. **Validate**: Check audit.jsonl, verify no errors in loop.log

---

### Production Deployment

1. **Backup vault**: `tar -czf AI_Employee_Vault_backup_$(date +%Y%m%d).tar.gz AI_Employee_Vault/`
2. **Stop Phase 2 processes**: `pkill -f "gmail_watcher|approval_watcher"`
3. **Update vault files**:
   - Create `Business_Goals.md`, `Bank_Transactions.md`
   - Initialize log files: `claude-usage.jsonl`, `audit.jsonl`, `watchdog-state.json`
4. **Start Phase 3 processes**:
   ```bash
   cd phase-3-gold
   uv run python ../phase-2-silver/gmail_watcher.py &  # Reuse Phase 2 watcher
   uv run python ../phase-2-silver/approval_watcher.py &
   uv run python watchdog.py &
   uv run python run_orchestrator.py  # On-demand or via cron
   ```
5. **Monitor for 24 hours**: Check logs, Dashboard, first Monday briefing

---

### Rollback Plan

If Phase 3 has critical issues:

1. **Stop Phase 3 processes**: `pkill -f "watchdog.py|run_orchestrator.py"`
2. **Restore vault backup**: `tar -xzf AI_Employee_Vault_backup_<date>.tar.gz`
3. **Restart Phase 2 processes**:
   ```bash
   cd phase-2-silver
   uv run python gmail_watcher.py &
   uv run python approval_watcher.py &
   uv run python run_orchestrator.py  # Original Phase 2 loop
   ```
4. **Phase 2 continues**: All Phase 2 functionality intact (no breaking changes)

---

## Success Criteria (from spec.md)

Phase 3 is considered complete when all 10 success criteria are met:

1. ✅ **SC-001**: CEO briefing auto-generated every Monday within 30 minutes of 8 AM
2. ✅ **SC-002**: Revenue tracking 100% accurate (Dashboard matches Bank_Transactions.md)
3. ✅ **SC-003**: Task completion rate improved 30% (avg <25h, down from 36h Phase 2 baseline)
4. ✅ **SC-004**: Odoo sync 99.9% reliable (<1 in 1000 transactions fail)
5. ✅ **SC-005**: Watchdog restores crashed sentinels within 90 seconds
6. ✅ **SC-006**: System uptime 99.5% (7+ days without manual restarts)
7. ✅ **SC-007**: Audit log complete (100% of external actions logged as valid JSON)
8. ✅ **SC-008**: Zero data loss (graceful recovery from malformed files)
9. ✅ **SC-009**: User reports "high confidence" after reviewing 2 weeks of briefings/audit logs
10. ✅ **SC-010**: Cost optimization recommendations identify >=1 actionable improvement per week

**Validation Method**: Run Phase 3 for 2 weeks, collect metrics, review with user.

---

## Next Steps

**After `/sp.plan` approval**:

1. **Run `/sp.tasks`**: Generate granular implementation tasks (T001–T042) from this plan
2. **Begin Implementation**: Start with Phase 1 (Setup), then Phase 2 (Business Intelligence)
3. **Iterate**: Complete phases sequentially, run tests after each phase
4. **Monitor**: Check audit.jsonl, loop.log, watchdog.log daily
5. **Review**: First CEO briefing generation on Monday (validate all 5 sections)

**Estimated Timeline**:
- Phase 1 (Setup): 1 day
- Phase 2 (Business Intelligence): 2 days
- Phase 3 (CEO Briefing): 2 days
- Phase 4 (Odoo): 2 days (optional, can skip)
- Phase 5 (Enhanced Loop): 2 days
- Phase 6 (Watchdog): 1 day
- Phase 7 (Audit Logging): 1 day
- Phase 8 (Integration Tests): 1 day
- **Total**: 10-12 days (8-10 days if skipping Odoo)

**Parallel Work Opportunities**:
- Phase 2 and Phase 4 can be developed in parallel (independent)
- Phase 7 can be developed in parallel with Phases 2-6 (logging is cross-cutting)

---

**Plan Status**: ✅ COMPLETE — Ready for `/sp.tasks` command
