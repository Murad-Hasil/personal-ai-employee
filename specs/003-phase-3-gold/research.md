# Research & Technical Decisions: Phase 3 — Gold Tier

**Feature**: 003-phase-3-gold  
**Created**: 2026-02-20  
**Purpose**: Document research findings, technical decisions, and rationale for all Phase 3 implementation choices

---

## Research Tasks Overview

This document resolves all technical unknowns identified during planning for Phase 3 Gold Tier implementation. Key research areas:

1. Business intelligence file schemas (Business_Goals.md, Bank_Transactions.md)
2. CEO briefing generation patterns and scheduling
3. Odoo JSON-RPC integration via MCP
4. Enhanced loop completion strategies (file-movement pattern)
5. Process monitoring and PID-based watchdog patterns
6. Structured audit logging formats (JSON Lines)

---

## R1: Business Intelligence File Schemas

### Decision: YAML Front-Matter + Markdown Body Format

**Problem**: How should Business_Goals.md and Bank_Transactions.md be structured for both human readability (Obsidian) and machine parsing (Python)?

**Solution**: Use YAML front-matter for structured data, Markdown tables/body for human-readable content.

**Rationale**:
- YAML front-matter is standard in Obsidian (natively supported)
- Python `pyyaml` + `python-frontmatter` libraries provide robust parsing
- Markdown body allows human editing without breaking machine parsing
- Follows existing vault convention (Phase 2 uses YAML in task files)

**Alternatives Considered**:
1. **Pure JSON files**: Rejected — not human-editable in Obsidian, breaks vault UX
2. **CSV for transactions**: Rejected — no metadata support, poor for complex fields
3. **Custom DSL**: Rejected — unnecessary complexity, no tooling support

**Business_Goals.md Schema**:
```yaml
---
fiscal_year: 2026
current_quarter: Q1 2026
quarterly_target: 50000
annual_target: 200000
currency: USD
last_updated: 2026-02-20T10:00:00Z
---

# Strategic Business Goals

## Q1 2026 Objectives
- Achieve $50,000 in revenue
- Onboard 10 new clients
- Launch product feature X

## Annual 2026 Goals
- $200,000 total revenue
- 50+ active clients
- Expand to 3 markets
```

**Bank_Transactions.md Schema**:
```yaml
---
last_sync: 2026-02-20T10:00:00Z
transaction_count: 25
total_revenue_ytd: 12000
total_expenses_ytd: 3500
---

# Bank Transactions

| Transaction ID | Date       | Amount  | Category | Description          | Synced to Odoo |
|----------------|------------|---------|----------|----------------------|----------------|
| TXN-001        | 2026-01-05 | 2500.00 | revenue  | Client A invoice     | true           |
| TXN-002        | 2026-01-12 | 1500.00 | revenue  | Client B payment     | true           |
| TXN-003        | 2026-01-15 | -500.00 | expense  | Server hosting       | false          |
```

**Implementation Notes**:
- Use `python-frontmatter` library (add to phase-3-gold pyproject.toml)
- For transactions, parse Markdown table with `pandas.read_markdown()` or regex
- Default values if file missing: quarterly_target=0, annual_target=0, empty transaction list

---

## R2: Revenue Progress Calculation Algorithm

### Decision: Pro-Rata Time Comparison with Tolerance Bands

**Problem**: How to determine if revenue is "on-track", "at-risk", or "behind" relative to time-based targets?

**Solution**: Calculate expected pro-rata revenue based on elapsed time, then apply tolerance bands:
- **On-track**: actual within ±10% of expected
- **At-risk**: actual 10-25% below expected
- **Behind**: actual >25% below expected

**Algorithm**:
```python
def calculate_status(actual, target, start_date, end_date, current_date):
    """
    Returns: (status: str, progress_pct: float, expected_pct: float)
    """
    total_days = (end_date - start_date).days
    elapsed_days = (current_date - start_date).days
    
    expected_pct = (elapsed_days / total_days) * 100
    actual_pct = (actual / target) * 100 if target > 0 else 0
    
    variance_pct = actual_pct - expected_pct
    
    if variance_pct >= -10:
        status = "on-track"
    elif variance_pct >= -25:
        status = "at-risk"
    else:
        status = "behind"
    
    return status, actual_pct, expected_pct
```

**Rationale**:
- Pro-rata calculation is industry-standard for financial tracking
- Tolerance bands prevent false alarms from minor fluctuations
- Three-tier system provides actionable signals without complexity

**Edge Cases**:
- If target is 0, always return "on-track" with 0% progress
- If current_date < start_date, return "pending" status
- If current_date > end_date, return "overdue" status (period completed)

---

## R3: CEO Briefing Scheduling Strategy

### Decision: Time-Window Check (Not Cron-Based)

**Problem**: How to trigger Monday 8 AM briefing generation without external cron/systemd timer?

**Solution**: Orchestrator checks "Should I generate briefing?" on every run:
1. Is today Monday?
2. Is current time >= 8:00 AM?
3. Does `/Briefings/BRIEFING_YYYY-MM-DD.md` for this week's Monday already exist?
4. If (1) AND (2) AND NOT (3): generate briefing

**Rationale**:
- Self-contained: no external dependencies (cron, systemd)
- Idempotent: runs safely on every orchestrator invocation
- Flexible: first orchestrator run after 8 AM Monday triggers it (doesn't require exact timing)
- Follows Phase 2 pattern (loop checks conditions, takes action if needed)

**Alternatives Considered**:
1. **Systemd timer**: Rejected — requires Linux, root/user config, not cross-platform
2. **Python `schedule` library**: Rejected — requires long-running process, adds dependency
3. **Marker file with timestamp**: Considered but redundant (briefing file itself is the marker)

**Week Boundary Calculation**:
```python
from datetime import datetime, timedelta

def get_week_boundaries(date):
    """Returns (week_start: Monday, week_end: Sunday) for given date."""
    # ISO week: Monday = 0, Sunday = 6
    days_since_monday = date.weekday()
    week_start = date - timedelta(days=days_since_monday)
    week_end = week_start + timedelta(days=6)
    return week_start, week_end

def should_generate_briefing(now: datetime, vault_path: Path) -> bool:
    """Check if briefing should be generated."""
    if now.weekday() != 0:  # Not Monday
        return False
    if now.hour < 8:  # Before 8 AM
        return False
    
    # Check if already generated
    week_start, _ = get_week_boundaries(now)
    briefing_file = vault_path / "Briefings" / f"BRIEFING_{week_start.strftime('%Y-%m-%d')}.md"
    return not briefing_file.exists()
```

---

## R4: Task Velocity and Bottleneck Detection

### Decision: Metadata-Based Duration Tracking

**Problem**: How to calculate task completion time and identify bottlenecks?

**Solution**: Use task file metadata (.meta.md sidecars from Phase 2) to track timestamps:
- `created_at`: when task file first appeared in /Needs_Action
- `moved_to_done_at`: when file moved to /Done
- Duration = moved_to_done_at - created_at

**Bottleneck Threshold**: Tasks with duration > 48 hours

**Rationale**:
- Metadata sidecars already exist in Phase 2 (no schema change)
- Timestamps are authoritative (written by orchestrator)
- 48h threshold based on spec acceptance criteria (distinguishes normal vs slow tasks)

**CEO Briefing Metrics**:
```python
def analyze_task_velocity(vault_path: Path, week_start: date, week_end: date):
    """
    Returns: {
        'total_completed': int,
        'avg_duration_hours': float,
        'bottlenecks': [(task_name, duration_hours), ...],  # sorted desc
        'fastest_tasks': [(task_name, duration_hours), ...]  # sorted asc
    }
    """
    done_folder = vault_path / "Done"
    tasks_in_week = []
    
    for task_file in done_folder.glob("*.md"):
        meta = read_metadata(task_file)  # .meta.md sidecar
        moved_at = parse_iso(meta.get("moved_to_done_at"))
        
        if week_start <= moved_at.date() <= week_end:
            created_at = parse_iso(meta.get("created_at"))
            duration_hours = (moved_at - created_at).total_seconds() / 3600
            tasks_in_week.append((task_file.name, duration_hours))
    
    avg_duration = sum(d for _, d in tasks_in_week) / len(tasks_in_week) if tasks_in_week else 0
    bottlenecks = [(n, d) for n, d in tasks_in_week if d > 48]
    bottlenecks.sort(key=lambda x: x[1], reverse=True)
    
    return {
        'total_completed': len(tasks_in_week),
        'avg_duration_hours': avg_duration,
        'bottlenecks': bottlenecks[:5],  # top 5 slowest
        'fastest_tasks': sorted(tasks_in_week, key=lambda x: x[1])[:3]
    }
```

---

## R5: Claude API Cost Tracking

### Decision: Token Counter Middleware Pattern

**Problem**: How to track Claude API token usage for cost optimization recommendations?

**Solution**: Wrap `anthropic.Anthropic().messages.create()` calls with a decorator that logs token usage to `/Logs/claude-usage.jsonl`:

```python
def track_claude_usage(func):
    """Decorator to log Claude API token usage."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        response = func(*args, **kwargs)
        
        usage = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "model": response.model,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
            "estimated_cost_usd": calculate_cost(response.usage, response.model)
        }
        
        with open(vault_path / "Logs" / "claude-usage.jsonl", "a") as f:
            f.write(json.dumps(usage) + "\n")
        
        return response
    return wrapper
```

**Cost Calculation** (based on Anthropic pricing as of 2026):
- Sonnet 4.5: $3.00 per 1M input tokens, $15.00 per 1M output tokens
- Haiku 3.5: $0.25 per 1M input tokens, $1.25 per 1M output tokens

**CEO Briefing Cost Analysis**:
```python
def analyze_weekly_costs(vault_path: Path, week_start: date, week_end: date):
    """Parse claude-usage.jsonl for weekly totals and recommendations."""
    usage_log = vault_path / "Logs" / "claude-usage.jsonl"
    weekly_cost = 0
    total_tokens = 0
    call_count = 0
    
    with open(usage_log) as f:
        for line in f:
            entry = json.loads(line)
            ts = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
            
            if week_start <= ts.date() <= week_end:
                weekly_cost += entry["estimated_cost_usd"]
                total_tokens += entry["total_tokens"]
                call_count += 1
    
    avg_tokens_per_call = total_tokens / call_count if call_count > 0 else 0
    
    recommendations = []
    if avg_tokens_per_call > 1000:
        recommendations.append("Consider shortening system prompts (avg >1000 tokens/call)")
    if call_count > 500:
        recommendations.append(f"High API usage: {call_count} calls this week — review loop efficiency")
    
    return {
        "total_cost_usd": round(weekly_cost, 2),
        "total_tokens": total_tokens,
        "call_count": call_count,
        "avg_tokens_per_call": round(avg_tokens_per_call),
        "recommendations": recommendations
    }
```

**Rationale**:
- JSON Lines format (same as audit log) for easy parsing
- Decorator pattern is non-invasive (wraps existing brain/planner calls)
- Cost estimate helps user understand Claude budget
- Recommendations are rule-based (simple thresholds, no ML needed)

---

## R6: Odoo JSON-RPC Integration via MCP

### Decision: Use Existing odoo-mcp Server (No Custom Implementation)

**Problem**: How to integrate with Odoo Community for accounting sync?

**Solution**: Configure `odoo-mcp` MCP server (community package) and call via MCP protocol. Do NOT implement custom Odoo JSON-RPC client.

**MCP Server Configuration** (.env):
```env
# Odoo MCP Configuration (optional — skip if no Odoo instance)
ODOO_ENABLED=true
ODOO_URL=http://localhost:8069
ODOO_DB=demo
ODOO_USERNAME=admin
ODOO_PASSWORD=admin
```

**MCP Tools Available** (from odoo-mcp):
- `odoo_create_journal_entry`: Create account.move (journal entry)
- `odoo_search_records`: Query existing records
- `odoo_read_record`: Get record details by ID

**Integration Pattern**:
```python
# phase-3-gold/orchestrator/odoo_sync.py
import os
from anthropic import Anthropic

def sync_transaction_to_odoo(transaction: dict, vault: Vault) -> dict:
    """
    Sync a Bank_Transactions.md entry to Odoo via MCP.
    Returns: {"status": "success"|"failed", "odoo_entry_id": int|None, "error": str|None}
    """
    if not os.getenv("ODOO_ENABLED", "false").lower() == "true":
        return {"status": "skipped", "odoo_entry_id": None, "error": "Odoo disabled in .env"}
    
    client = Anthropic()
    
    # Call Claude with odoo_create_journal_entry tool
    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=512,
        tools=[ODOO_CREATE_JOURNAL_ENTRY_TOOL],  # MCP tool schema
        messages=[{
            "role": "user",
            "content": f"Create Odoo journal entry for: {transaction}"
        }]
    )
    
    # Extract tool use result
    for block in response.content:
        if block.type == "tool_use" and block.name == "odoo_create_journal_entry":
            return {
                "status": "success",
                "odoo_entry_id": block.input.get("entry_id"),
                "error": None
            }
    
    return {"status": "failed", "odoo_entry_id": None, "error": "No tool_use in response"}
```

**Rationale**:
- odoo-mcp is battle-tested community package (don't reinvent wheel)
- MCP abstraction handles authentication, session management, error retries
- Claude can reason about Odoo responses (e.g., validation errors)
- Graceful degradation: if ODOO_ENABLED=false, sync is skipped (optional feature)

**Alternatives Considered**:
1. **Direct `xmlrpc.client` calls**: Rejected — complex session management, no error handling
2. **Custom Odoo REST API**: Rejected — Odoo Community doesn't include REST by default
3. **CSV export to Odoo import**: Rejected — no bidirectional sync, requires manual import

**Transaction Sync State Tracking**:
- Add `synced_to_odoo: true` field to transaction Markdown table after successful sync
- Add `odoo_entry_id: 123` to track Odoo record ID
- On sync failure, add `sync_error: "Auth failed"` to help debugging

---

## R7: Enhanced Loop File-Movement Pattern

### Decision: State Machine with Retry-Until-Success Strategy

**Problem**: How to ensure orchestrator doesn't exit until task file moves to /Done?

**Solution**: Implement a task state machine with explicit transitions and retry logic:

**States**:
1. `PENDING` — task in /Needs_Action, not yet processed
2. `PLANNING` — PLAN step in progress
3. `PLANNED` — PLAN_*.md exists, ready for DECIDE
4. `DECIDING` — Brain reasoning in progress
5. `AWAITING_APPROVAL` — HITL gate, waiting for approval signal
6. `APPROVED` — Approval granted, ready for ACT
7. `ACTING` — Executing action (email send, Odoo sync)
8. `RETRYING` — Action failed, retrying with backoff
9. `COMPLETED` — File moved to /Done
10. `FAILED` — Max retries exhausted, task marked failed

**Loop Exit Conditions**:
- State == `COMPLETED`: Success, pick next task or exit
- State == `FAILED`: Log error, pick next task or exit
- State == `AWAITING_APPROVAL` AND timeout > 24h: Move to /Rejected, pick next task

**Retry Logic**:
```python
MAX_RETRIES = 3
RETRY_DELAYS = [10, 20, 40]  # seconds (exponential backoff)

class TaskStateMachine:
    def __init__(self, task_file: Path):
        self.task_file = task_file
        self.state = "PENDING"
        self.retry_count = 0
    
    def transition(self, new_state: str):
        """Transition to new state with logging."""
        vault.log(f"Task {self.task_file.name}: {self.state} → {new_state}")
        self.state = new_state
    
    def handle_action_failure(self, error: str):
        """Handle ACT step failure with retry logic."""
        if self.retry_count < MAX_RETRIES:
            delay = RETRY_DELAYS[self.retry_count]
            vault.log(f"WARN: Action failed ({error}), retrying in {delay}s (attempt {self.retry_count + 1}/{MAX_RETRIES})")
            time.sleep(delay)
            self.retry_count += 1
            self.transition("RETRYING")
            return "RETRY"
        else:
            vault.log(f"ERROR: Max retries exhausted for {self.task_file.name}, marking failed")
            self.transition("FAILED")
            return "GIVE_UP"
```

**Rationale**:
- Explicit states make debugging easy (log shows exact stuck point)
- Retry logic handles transient errors (network blips, API rate limits)
- 24h approval timeout prevents infinite waits
- State machine is testable (can mock transitions)

**Polling Strategy for AWAITING_APPROVAL**:
```python
def wait_for_approval(task_name: str, vault: Vault, timeout_hours=24):
    """
    Poll approval-signals.log every 30 seconds until APPROVED or timeout.
    Returns: "APPROVED" | "REJECTED" | "TIMEOUT"
    """
    start_time = datetime.now()
    poll_interval = 30  # seconds
    
    while True:
        signals = vault.read_approval_signals()
        for signal in signals:
            if signal.startswith(f"APPROVED:{task_name}:"):
                return "APPROVED"
            if signal.startswith(f"REJECTED:{task_name}:"):
                return "REJECTED"
        
        elapsed = (datetime.now() - start_time).total_seconds() / 3600
        if elapsed > timeout_hours:
            vault.log(f"WARN: Approval timeout for {task_name} ({timeout_hours}h elapsed)")
            return "TIMEOUT"
        
        time.sleep(poll_interval)
```

---

## R8: Watchdog Process PID Monitoring Pattern

### Decision: PID File + `/proc` Check with SIGTERM/SIGKILL Restart

**Problem**: How to detect if a sentinel process (gmail_watcher, approval_watcher) has crashed?

**Solution**: Each sentinel writes its PID to a file on startup. Watchdog reads PIDs and checks `/proc/{pid}` every 60 seconds.

**Sentinel PID File Pattern**:
```python
# In gmail_watcher.py (Phase 2 — modify for Phase 3)
import os

def main():
    pid_file = Path("/tmp/gmail_watcher.pid")  # Or vault/Logs/pids/
    pid_file.write_text(str(os.getpid()))
    
    try:
        # Existing watcher loop
        while not _stop:
            poll_gmail()
            time.sleep(interval)
    finally:
        pid_file.unlink(missing_ok=True)
```

**Watchdog Health Check**:
```python
import os
import signal
import subprocess
from pathlib import Path

class SentinelMonitor:
    def __init__(self, name: str, pid_file: Path, start_command: list[str]):
        self.name = name
        self.pid_file = pid_file
        self.start_command = start_command
        self.restart_count = 0
        self.last_restart = None
    
    def is_alive(self) -> bool:
        """Check if process is alive via /proc."""
        if not self.pid_file.exists():
            return False
        
        try:
            pid = int(self.pid_file.read_text().strip())
            # Check /proc/{pid}/status (Linux) or use psutil.pid_exists() (cross-platform)
            return Path(f"/proc/{pid}").exists()
        except (ValueError, OSError):
            return False
    
    def restart(self):
        """Kill zombie if exists, then spawn new process."""
        # Clean up stale PID
        if self.pid_file.exists():
            try:
                pid = int(self.pid_file.read_text().strip())
                os.kill(pid, signal.SIGTERM)  # Graceful shutdown
                time.sleep(5)
                if Path(f"/proc/{pid}").exists():
                    os.kill(pid, signal.SIGKILL)  # Force kill zombie
            except (ProcessLookupError, ValueError, OSError):
                pass
            finally:
                self.pid_file.unlink(missing_ok=True)
        
        # Spawn new process
        subprocess.Popen(self.start_command, start_new_session=True)
        self.restart_count += 1
        self.last_restart = datetime.now()
        vault.log(f"INFO: Restarted {self.name}, restart count: {self.restart_count}")
```

**Crash Loop Detection**:
```python
CRASH_LOOP_THRESHOLD = 5  # restarts
CRASH_LOOP_WINDOW = 600   # 10 minutes

def is_crash_loop(monitor: SentinelMonitor) -> bool:
    """Detect if sentinel is in crash loop."""
    if monitor.restart_count < CRASH_LOOP_THRESHOLD:
        return False
    
    if monitor.last_restart is None:
        return False
    
    elapsed = (datetime.now() - monitor.last_restart).total_seconds()
    return elapsed < CRASH_LOOP_WINDOW
```

**Rationale**:
- PID files are standard Unix pattern (simple, no dependencies)
- `/proc` check is reliable (zombie processes have /proc entry but are dead)
- SIGTERM before SIGKILL is graceful (allows cleanup)
- Crash loop detection prevents infinite restart cycles
- `subprocess.Popen(..., start_new_session=True)` detaches child from watchdog (no orphans)

**Alternatives Considered**:
1. **`psutil` library**: Considered but adds dependency — `/proc` check is sufficient for Linux/WSL
2. **Systemd integration**: Rejected — requires root, not portable
3. **Heartbeat files**: Rejected — requires sentinel modification, more complex than PID check

**Watchdog State Persistence**:
```json
// /Logs/watchdog-state.json
{
  "gmail_watcher": {
    "pid": 12345,
    "last_check": "2026-02-20T10:00:00Z",
    "restart_count": 0,
    "crash_loop_disabled": false
  },
  "approval_watcher": {
    "pid": 12346,
    "last_check": "2026-02-20T10:00:00Z",
    "restart_count": 2,
    "crash_loop_disabled": false
  }
}
```

---

## R9: Structured Audit Logging Format

### Decision: JSON Lines (JSONL) with Standard Schema

**Problem**: What format should `/Logs/audit.jsonl` use for compliance and debugging?

**Solution**: Use JSON Lines format (one JSON object per line, newline-separated) with fixed schema:

**Schema**:
```json
{
  "timestamp": "2026-02-20T14:32:10.123456Z",
  "action": "send_email",
  "actor": "claude-orchestrator",
  "target": "client@example.com",
  "outcome": "success",
  "error": null,
  "metadata": {
    "subject": "Re: Invoice",
    "message_id": "abc123@gmail.com",
    "task_file": "email-client-invoice.md"
  }
}
```

**Field Definitions**:
- `timestamp`: ISO 8601 UTC (microsecond precision for ordering)
- `action`: Enum string (send_email, odoo_journal_entry, complete_task, move_file, etc.)
- `actor`: Always "claude-orchestrator" (future: could distinguish brain/planner/watcher)
- `target`: Resource acted upon (email address, file path, Odoo record ID)
- `outcome`: Enum ("success" | "failed" | "pending")
- `error`: Optional error message (null if success)
- `metadata`: Optional dict with action-specific details

**Logging Helper**:
```python
import json
from pathlib import Path
from datetime import datetime

class AuditLogger:
    def __init__(self, vault_path: Path):
        self.log_file = vault_path / "Logs" / "audit.jsonl"
    
    def log(self, action: str, target: str, outcome: str, error: str = None, metadata: dict = None):
        """Append audit entry to log."""
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": action,
            "actor": "claude-orchestrator",
            "target": target,
            "outcome": outcome,
            "error": error,
            "metadata": metadata or {}
        }
        
        with open(self.log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")
```

**Log Rotation**:
```python
def rotate_audit_log_if_needed(vault_path: Path):
    """Rotate audit.jsonl if >100MB."""
    audit_log = vault_path / "Logs" / "audit.jsonl"
    
    if not audit_log.exists():
        return
    
    size_mb = audit_log.stat().st_size / (1024 * 1024)
    if size_mb < 100:
        return
    
    # Rotate: audit.jsonl → audit.jsonl.1, audit.jsonl.1 → audit.jsonl.2, etc.
    for i in range(9, 0, -1):
        old = vault_path / "Logs" / f"audit.jsonl.{i}"
        new = vault_path / "Logs" / f"audit.jsonl.{i+1}"
        if old.exists():
            old.rename(new)
    
    audit_log.rename(vault_path / "Logs" / "audit.jsonl.1")
    audit_log.touch()  # Create new empty file
    
    # Log rotation event as first entry
    AuditLogger(vault_path).log(
        action="log_rotation",
        target="audit.jsonl",
        outcome="success",
        metadata={"rotated_size_mb": round(size_mb, 2)}
    )
```

**Rationale**:
- JSON Lines is industry standard (Elasticsearch, Splunk, CloudWatch all support it)
- One-line-per-entry allows streaming, parallel processing, `jq` queries
- Fixed schema enables indexing, alerting, compliance reporting
- Rotation prevents unbounded growth (10 archives = 1GB max)

**Query Examples**:
```bash
# Count actions by type
cat audit.jsonl | jq -r '.action' | sort | uniq -c

# Find all failed actions in last 7 days
cat audit.jsonl | jq -c 'select(.outcome == "failed" and .timestamp > "2026-02-13")'

# Extract all email sends to specific recipient
cat audit.jsonl | jq -c 'select(.action == "send_email" and .target == "client@example.com")'
```

---

## R10: CEO Briefing Markdown Schema

### Decision: YAML Front-Matter + Structured Sections

**Problem**: What schema should `/Briefings/BRIEFING_YYYY-MM-DD.md` use?

**Solution**: YAML front-matter for metadata, fixed Markdown sections for report body.

**Schema**:
```yaml
---
week_start: 2026-02-17
week_end: 2026-02-23
generated_at: 2026-02-17T08:05:32Z
fiscal_quarter: Q1 2026
---

# Monday Morning CEO Briefing
**Week of February 17-23, 2026**

## 📊 Revenue Summary

| Metric                  | This Week | Quarter to Date | Annual to Date |
|-------------------------|-----------|-----------------|----------------|
| Revenue                 | $5,000    | $12,000         | $12,000        |
| Target (Pro-Rata)       | $3,846    | $13,333         | $6,667         |
| Status                  | ✅ On-track | ⚠️ At-risk     | ✅ On-track   |
| Variance                | +30%      | -10%            | +80%           |

**Notes**:
- Strong week driven by Client A renewal ($2,500)
- Q1 slightly behind pace but recoverable
- Annual tracking well ahead (only 6 weeks elapsed)

---

## ⚡ Task Velocity

| Metric                  | This Week |
|-------------------------|-----------|
| Tasks Completed         | 15        |
| Avg Time to Completion  | 28 hours  |
| Fastest Task            | 6 hours   |
| Slowest Task            | 72 hours  |

**Velocity Trend**: Improving (previous week: 36h avg)

---

## 🚧 Bottlenecks

Tasks that took >48 hours this week:

1. **email-client-b-proposal.md** (72 hours)
   - Reason: Awaited approval for 52 hours before action
   - Recommendation: Check approval notifications

2. **APPROVAL_send_email_client-c.md** (65 hours)
   - Reason: Multiple email send retries (Gmail API 500 errors)
   - Recommendation: Investigate Gmail API health

---

## 💰 Cost Optimization

| Metric                  | This Week |
|-------------------------|-----------|
| Claude API Calls        | 342       |
| Total Tokens            | 425,000   |
| Estimated Cost          | $6.20     |
| Avg Tokens/Call         | 1,243     |

**Recommendations**:
- ⚠️ System prompt averaging 1,243 tokens/call — consider shortening by 20%
- ✅ Planner prompt optimized last week (down from 1,800 tokens)
- 💡 Potential savings: ~$1.50/week by caching Business_Goals.md in prompt

---

## 🎯 Strategic Recommendations

1. **Revenue Recovery Plan**: Q1 is 10% behind pace. To hit $50K target, need $38K in remaining 7 weeks (~$5.4K/week vs $3.8K current pace)
2. **Approval Workflow**: 3 tasks delayed >24h for approval this week. Consider daily approval check reminders.
3. **Gmail API Reliability**: 12 send failures this week (3% failure rate). Monitor for recurring issues.

---

**Generated by**: Claude Orchestrator (Phase 3 Gold Tier)  
**Next Briefing**: Monday, February 24, 2026
```

**Rationale**:
- YAML front-matter allows programmatic querying (e.g., "show all Q1 briefings")
- Structured sections make it scannable for human reader
- Emoji icons improve readability in Obsidian
- Tables provide at-a-glance metrics
- Recommendations section is actionable

---

## Summary of Technical Decisions

| Research Area | Decision | Key Dependency |
|---------------|----------|----------------|
| Business file schemas | YAML + Markdown tables | `python-frontmatter`, `pandas` |
| Revenue tracking | Pro-rata with tolerance bands | `datetime` math |
| Briefing scheduling | Time-window check (not cron) | Orchestrator loop |
| Task velocity | Metadata-based duration | Phase 2 .meta.md |
| Cost tracking | Token counter decorator | `claude-usage.jsonl` |
| Odoo integration | MCP server (odoo-mcp) | MCP protocol |
| Enhanced loop | State machine + retry logic | Explicit state transitions |
| Watchdog monitoring | PID files + /proc check | `/proc` filesystem |
| Audit logging | JSON Lines format | Fixed schema, rotation |
| Briefing schema | YAML + Markdown sections | Structured template |

**All decisions align with Phase 3 constraints**:
- ✅ All logic in `/phase-3-gold` folder
- ✅ Local-first (vault remains source of truth)
- ✅ No cloud dependencies
- ✅ Follows Four-Layer Architecture (Brain/Memory/Senses/Hands)
- ✅ HITL gate preserved for sensitive actions
- ✅ Modular, testable components

---

**Next Steps**: Proceed to Phase 1 (data-model.md, contracts, quickstart.md) using these research findings.
