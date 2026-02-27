# Data Model: Phase 3 — Gold Tier

**Feature**: 003-phase-3-gold  
**Created**: 2026-02-20  
**Purpose**: Define all data entities, schemas, validation rules, and state transitions for Phase 3

---

## Overview

Phase 3 introduces 5 new core entities and extends 2 Phase 2 entities. All data resides in the Obsidian vault as Markdown files with YAML front-matter, maintaining local-first architecture.

**New Entities**:
1. Business Goals
2. Revenue Transaction
3. CEO Briefing
4. Watchdog State
5. Audit Log Entry

**Extended Entities** (from Phase 2):
6. Task Metadata (add duration tracking fields)
7. Claude Usage Log (new log file)

---

## Entity Definitions

### 1. Business Goals

**Purpose**: Strategic revenue targets and objectives that guide AI decision-making

**Storage**: `/AI_Employee_Vault/Business_Goals.md` (single file, updated manually by user)

**Schema**:
```yaml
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
```

**Field Definitions**:

| Field              | Type     | Required | Validation                                    |
|--------------------|----------|----------|-----------------------------------------------|
| `fiscal_year`      | integer  | Yes      | 4-digit year (e.g., 2026)                     |
| `current_quarter`  | string   | Yes      | Format: "Q[1-4] YYYY"                         |
| `quarterly_target` | decimal  | Yes      | >= 0, precision 2 decimal places              |
| `annual_target`    | decimal  | Yes      | >= 0, >= quarterly_target * 4                 |
| `currency`         | string   | Yes      | ISO 4217 code (Phase 3 only supports "USD")   |
| `last_updated`     | datetime | Yes      | ISO 8601 format with timezone                 |

**Validation Rules**:
- `annual_target` should be >= `quarterly_target * 4` (warning if violated)
- `current_quarter` must match current calendar quarter based on system date (warning if stale)
- `last_updated` must be within last 90 days (error if older — goals considered invalid)

**Default Values** (if file missing):
```yaml
fiscal_year: <current year>
current_quarter: <computed from current date>
quarterly_target: 0
annual_target: 0
currency: "USD"
last_updated: <current timestamp>
```

**Relationships**: None (foundational entity)

---

### 2. Revenue Transaction

**Purpose**: Individual financial revenue/expense records for business intelligence

**Storage**: `/AI_Employee_Vault/Bank_Transactions.md` (single file, Markdown table format)

**Schema**:
```yaml
---
last_sync: "2026-02-20T10:00:00Z"
transaction_count: 25
total_revenue_ytd: 12000.00
total_expenses_ytd: 3500.00
---

# Bank Transactions

| Transaction ID | Date       | Amount   | Category | Description          | Synced to Odoo | Odoo Entry ID | Sync Error |
|----------------|------------|----------|----------|----------------------|----------------|---------------|------------|
| TXN-001        | 2026-01-05 | 2500.00  | revenue  | Client A invoice     | true           | 45            |            |
| TXN-002        | 2026-01-12 | 1500.00  | revenue  | Client B payment     | true           | 46            |            |
| TXN-003        | 2026-01-15 | -500.00  | expense  | Server hosting       | false          |               |            |
```

**Field Definitions**:

| Field              | Type     | Required | Validation                                    |
|--------------------|----------|----------|-----------------------------------------------|
| `Transaction ID`   | string   | Yes      | Unique identifier (e.g., TXN-001)             |
| `Date`             | date     | Yes      | ISO 8601 date (YYYY-MM-DD)                    |
| `Amount`           | decimal  | Yes      | Positive for revenue, negative for expense    |
| `Category`         | enum     | Yes      | "revenue" or "expense"                        |
| `Description`      | string   | Yes      | Max 200 characters                            |
| `Synced to Odoo`   | boolean  | No       | Default: false                                |
| `Odoo Entry ID`    | integer  | No       | Odoo account.move ID (null if not synced)     |
| `Sync Error`       | string   | No       | Error message if sync failed (empty if success) |

**Validation Rules**:
- `Transaction ID` must be unique across all rows
- `Amount` and `Category` must agree (positive amount → revenue, negative → expense)
- If `Synced to Odoo` is true, `Odoo Entry ID` must be non-null
- `Date` must not be in the future (error if future date detected)

**Computed Fields** (YAML front-matter):
- `transaction_count`: Total rows in table
- `total_revenue_ytd`: Sum of all positive amounts (year-to-date)
- `total_expenses_ytd`: Sum of all negative amounts (absolute value, year-to-date)
- `last_sync`: Timestamp of last Odoo sync attempt

**State Transitions**:
1. **Unsynced** → **Synced** (when Odoo sync succeeds)
   - Set `Synced to Odoo = true`
   - Set `Odoo Entry ID = <returned ID>`
   - Clear `Sync Error`
   
2. **Unsynced** → **Sync Failed** (when Odoo sync fails)
   - Keep `Synced to Odoo = false`
   - Set `Sync Error = <error message>`

**Relationships**:
- References: Business Goals (for revenue target comparison)
- Referenced by: CEO Briefing (for weekly revenue summary)

---

### 3. CEO Briefing

**Purpose**: Weekly executive summary generated by Claude

**Storage**: `/AI_Employee_Vault/Briefings/BRIEFING_YYYY-MM-DD.md` (one file per week, named by Monday date)

**Schema**:
```yaml
---
week_start: "2026-02-17"
week_end: "2026-02-23"
generated_at: "2026-02-17T08:05:32Z"
fiscal_quarter: "Q1 2026"
---

# Monday Morning CEO Briefing
**Week of February 17-23, 2026**

## 📊 Revenue Summary
[Table with This Week, Quarter to Date, Annual to Date metrics]

## ⚡ Task Velocity
[Task completion metrics]

## 🚧 Bottlenecks
[Tasks >48h with reasons]

## 💰 Cost Optimization
[Claude API usage and recommendations]

## 🎯 Strategic Recommendations
[Actionable insights]
```

**Field Definitions** (YAML):

| Field            | Type     | Required | Validation                               |
|------------------|----------|----------|------------------------------------------|
| `week_start`     | date     | Yes      | Monday of the week (ISO 8601)            |
| `week_end`       | date     | Yes      | Sunday of the week (week_start + 6 days) |
| `generated_at`   | datetime | Yes      | ISO 8601 timestamp with timezone         |
| `fiscal_quarter` | string   | Yes      | Format: "Q[1-4] YYYY"                    |

**Content Sections** (Markdown body):

1. **Revenue Summary**: Table with columns:
   - Metric, This Week, Quarter to Date, Annual to Date

2. **Task Velocity**: Metrics including:
   - Tasks Completed (count)
   - Avg Time to Completion (hours)
   - Fastest/Slowest Task

3. **Bottlenecks**: Bulleted list of tasks with:
   - Task name
   - Duration (hours)
   - Reason for delay

4. **Cost Optimization**: Metrics including:
   - Claude API Calls (count)
   - Total Tokens
   - Estimated Cost ($)
   - Recommendations (bulleted list)

5. **Strategic Recommendations**: Numbered list (max 5 items)

**Validation Rules**:
- `week_start` must be a Monday (weekday == 0)
- `week_end` must be `week_start + 6 days` (Sunday)
- File name must match: `BRIEFING_{week_start}.md`
- `generated_at` must be >= `week_start` and >= Monday 8:00 AM
- Only one briefing per week (duplicates indicate error)

**Generation Triggers**:
1. Current day is Monday
2. Current time >= 8:00 AM local
3. No briefing file exists for current week's Monday

**Relationships**:
- References: Business Goals, Revenue Transactions, Task Metadata, Claude Usage Log
- Aggregates data from `/Done` folder, `/Logs/loop.log`, `/Logs/claude-usage.jsonl`

---

### 4. Watchdog State

**Purpose**: Track sentinel process health and restart history

**Storage**: `/AI_Employee_Vault/Logs/watchdog-state.json` (single file, JSON format)

**Schema**:
```json
{
  "gmail_watcher": {
    "pid": 12345,
    "pid_file": "/tmp/gmail_watcher.pid",
    "last_check": "2026-02-20T10:00:00Z",
    "restart_count": 0,
    "last_restart": null,
    "crash_loop_disabled": false,
    "status": "running"
  },
  "approval_watcher": {
    "pid": 12346,
    "pid_file": "/tmp/approval_watcher.pid",
    "last_check": "2026-02-20T10:00:00Z",
    "restart_count": 2,
    "last_restart": "2026-02-20T09:45:00Z",
    "crash_loop_disabled": false,
    "status": "running"
  }
}
```

**Field Definitions** (per sentinel):

| Field                 | Type     | Required | Validation                                  |
|-----------------------|----------|----------|---------------------------------------------|
| `pid`                 | integer  | Yes      | Process ID (> 0)                            |
| `pid_file`            | string   | Yes      | Absolute path to PID file                   |
| `last_check`          | datetime | Yes      | ISO 8601 timestamp (UTC)                    |
| `restart_count`       | integer  | Yes      | >= 0, incremented on each restart           |
| `last_restart`        | datetime | No       | ISO 8601 timestamp (null if never restarted)|
| `crash_loop_disabled` | boolean  | Yes      | True if auto-restart disabled               |
| `status`              | enum     | Yes      | "running" | "dead" | "zombie" | "disabled" |

**State Transitions**:

1. **running** → **dead** (PID not found in /proc)
   - Trigger: Watchdog health check fails
   - Action: Attempt restart

2. **dead** → **running** (after successful restart)
   - Increment `restart_count`
   - Update `last_restart`
   - Update `pid` with new process ID

3. **running** → **zombie** (PID exists but process unresponsive)
   - Trigger: Manual detection (future: heartbeat check)
   - Action: SIGKILL then restart

4. **running** → **disabled** (crash loop detected)
   - Trigger: `restart_count` >= 5 within 10 minutes
   - Set `crash_loop_disabled = true`
   - Log CRITICAL alert

**Validation Rules**:
- If `status == "running"`, PID must exist in /proc
- If `crash_loop_disabled == true`, status must be "disabled"
- `last_check` must be updated every 60 seconds (watchdog loop interval)

**Relationships**: None (operational state entity)

---

### 5. Audit Log Entry

**Purpose**: Immutable record of all external actions for compliance and debugging

**Storage**: `/AI_Employee_Vault/Logs/audit.jsonl` (append-only, JSON Lines format)

**Schema** (one JSON object per line):
```json
{"timestamp":"2026-02-20T14:32:10.123456Z","action":"send_email","actor":"claude-orchestrator","target":"client@example.com","outcome":"success","error":null,"metadata":{"subject":"Re: Invoice","message_id":"abc123@gmail.com","task_file":"email-client-invoice.md"}}
{"timestamp":"2026-02-20T14:35:22.654321Z","action":"odoo_journal_entry","actor":"claude-orchestrator","target":"TXN-001","outcome":"success","error":null,"metadata":{"odoo_entry_id":45,"amount":2500.00}}
{"timestamp":"2026-02-20T14:40:15.987654Z","action":"send_email","actor":"claude-orchestrator","target":"user@example.com","outcome":"failed","error":"Gmail API 403: Insufficient permissions","metadata":{"subject":"Test"}}
```

**Field Definitions**:

| Field        | Type     | Required | Validation                                  |
|--------------|----------|----------|---------------------------------------------|
| `timestamp`  | datetime | Yes      | ISO 8601 UTC with microseconds              |
| `action`     | enum     | Yes      | See Action Types table below                |
| `actor`      | string   | Yes      | Always "claude-orchestrator" (Phase 3)      |
| `target`     | string   | Yes      | Resource identifier (email, file, ID)       |
| `outcome`    | enum     | Yes      | "success" | "failed" | "pending"            |
| `error`      | string   | No       | Error message (null if success)             |
| `metadata`   | object   | No       | Action-specific key-value pairs             |

**Action Types**:

| Action Type            | Target Example           | Metadata Keys                           |
|------------------------|--------------------------|------------------------------------------|
| `send_email`           | recipient@example.com    | subject, message_id, task_file          |
| `odoo_journal_entry`   | TXN-001                  | odoo_entry_id, amount, account_code     |
| `complete_task`        | /Done/email-xyz.md       | original_path, duration_hours           |
| `move_file`            | /Approved/APPROVAL-*.md  | source_folder, dest_folder              |
| `generate_briefing`    | BRIEFING_2026-02-17.md   | week_start, week_end, sections_count    |
| `watchdog_restart`     | gmail_watcher            | old_pid, new_pid, restart_count         |
| `log_rotation`         | audit.jsonl              | rotated_size_mb, new_file_created       |

**Validation Rules**:
- `timestamp` must be monotonically increasing (each entry > previous)
- `action` must be one of the defined Action Types
- If `outcome == "failed"`, `error` must be non-null
- `metadata` keys must match action type's expected schema

**Rotation Policy**:
- Rotate when `audit.jsonl` exceeds 100MB
- Keep last 10 rotated files (audit.jsonl.1 through audit.jsonl.10)
- Delete audit.jsonl.11 and older
- First entry in new file after rotation is a `log_rotation` action

**Relationships**:
- References: All entities (logs actions on them)
- Queried by: CEO Briefing (for action counts, error summaries)

---

## Extended Entities (from Phase 2)

### 6. Task Metadata (Extended)

**Original (Phase 2)**: `.meta.md` sidecar files for each task in /Done

**Phase 3 Extensions**: Add duration tracking fields

**New Fields**:
```yaml
---
created_at: "2026-02-15T10:00:00Z"
moved_to_done_at: "2026-02-16T14:30:00Z"
duration_hours: 28.5
bottleneck: false  # true if duration > 48h
---
```

**Field Definitions** (new):

| Field               | Type     | Required | Validation                           |
|---------------------|----------|----------|--------------------------------------|
| `duration_hours`    | decimal  | Yes      | (moved_to_done_at - created_at) / 3600 |
| `bottleneck`        | boolean  | Yes      | true if duration_hours > 48          |

**Relationships**:
- Referenced by: CEO Briefing (for task velocity calculations)

---

### 7. Claude Usage Log (New)

**Purpose**: Track Claude API token usage for cost optimization

**Storage**: `/AI_Employee_Vault/Logs/claude-usage.jsonl` (append-only, JSON Lines format)

**Schema**:
```json
{"timestamp":"2026-02-20T10:00:00Z","model":"claude-sonnet-4-5-20250929","input_tokens":850,"output_tokens":320,"total_tokens":1170,"estimated_cost_usd":0.0073}
{"timestamp":"2026-02-20T10:05:00Z","model":"claude-sonnet-4-5-20250929","input_tokens":920,"output_tokens":410,"total_tokens":1330,"estimated_cost_usd":0.0089}
```

**Field Definitions**:

| Field                | Type     | Required | Validation                           |
|----------------------|----------|----------|--------------------------------------|
| `timestamp`          | datetime | Yes      | ISO 8601 UTC                         |
| `model`              | string   | Yes      | Claude model ID                      |
| `input_tokens`       | integer  | Yes      | >= 0                                 |
| `output_tokens`      | integer  | Yes      | >= 0                                 |
| `total_tokens`       | integer  | Yes      | input_tokens + output_tokens         |
| `estimated_cost_usd` | decimal  | Yes      | Calculated from Anthropic pricing    |

**Cost Calculation** (Sonnet 4.5):
```python
input_cost = (input_tokens / 1_000_000) * 3.00   # $3.00 per 1M input tokens
output_cost = (output_tokens / 1_000_000) * 15.00 # $15.00 per 1M output tokens
estimated_cost_usd = input_cost + output_cost
```

**Relationships**:
- Referenced by: CEO Briefing (for weekly cost analysis)

---

## Data Flow Diagrams

### Revenue Tracking Flow
```
Business_Goals.md
       ↓
    (quarterly_target, annual_target)
       ↓
Bank_Transactions.md → Parse transactions → Calculate totals
       ↓                                            ↓
 (revenue_ytd)                            (expected vs actual)
       ↓                                            ↓
    Dashboard.md ← Write status ← Compute status (on-track/at-risk/behind)
```

### CEO Briefing Generation Flow
```
Monday 8 AM check
       ↓
    (week_start, week_end)
       ↓
[Read Bank_Transactions.md] → Revenue summary
[Read /Done/*.md metadata]  → Task velocity + bottlenecks
[Read claude-usage.jsonl]   → Cost optimization
       ↓
    Generate BRIEFING_YYYY-MM-DD.md
       ↓
    Write to /Briefings/
       ↓
    Log to audit.jsonl (action: generate_briefing)
```

### Watchdog Monitoring Flow
```
Every 60 seconds
       ↓
Read watchdog-state.json
       ↓
For each sentinel:
    Check PID in /proc
       ↓
    [PID exists] → Update last_check → Continue
    [PID missing] → Log WARN → Restart process → Update restart_count
       ↓
    [restart_count >= 5 in 10 min] → Set crash_loop_disabled → Log CRITICAL
       ↓
Write updated watchdog-state.json
```

### Odoo Sync Flow
```
For each transaction in Bank_Transactions.md:
       ↓
    [Synced to Odoo == true] → Skip
    [Synced to Odoo == false]
       ↓
    Call odoo-mcp.create_journal_entry()
       ↓
    [Success] → Update row: Synced=true, Odoo Entry ID=<id>
              → Log to audit.jsonl (action: odoo_journal_entry, outcome: success)
       ↓
    [Failure] → Update row: Sync Error=<message>
              → Log to audit.jsonl (action: odoo_journal_entry, outcome: failed)
```

---

## Validation Summary

**On Orchestrator Startup**:
1. Validate `Business_Goals.md` exists and has valid schema
2. Validate `Bank_Transactions.md` exists and transaction IDs are unique
3. Validate `watchdog-state.json` exists and PIDs are valid

**On Every Loop Iteration**:
1. Compute revenue progress and update Dashboard
2. Check if CEO briefing should be generated (Monday 8 AM check)
3. Rotate audit.jsonl if >100MB
4. Validate task metadata on task completion

**Data Integrity Checks**:
- No duplicate transaction IDs in Bank_Transactions.md
- Briefing filenames match week_start dates
- Audit log timestamps are monotonically increasing
- Watchdog state last_check is < 120 seconds old (health check)

---

## Schema Evolution Policy

**Adding New Fields**:
- Must have default values (backward compatibility)
- Document in migration guide

**Removing Fields**:
- Deprecate for 1 phase before removal
- Provide migration script

**Changing Field Types**:
- Not allowed (create new field instead)
- Example: `quarterly_target` (decimal) cannot become integer

**File Format Changes**:
- Markdown structure must remain stable
- YAML front-matter can be extended
- Table columns can be added (append only, not reorder)

---

**Next Steps**: Generate API contracts (if needed) and quickstart guide in Phase 1
