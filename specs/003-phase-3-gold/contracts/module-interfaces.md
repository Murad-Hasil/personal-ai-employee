# Module Interface Contracts: Phase 3 — Gold Tier

**Purpose**: Define public interfaces for all Phase 3 Python modules

---

## Module: business_intelligence.py

**Location**: `phase-3-gold/orchestrator/business_intelligence.py`

**Purpose**: Parse Business_Goals.md and Bank_Transactions.md to compute revenue metrics

### Functions

#### `load_business_goals(vault_path: Path) -> dict`

**Description**: Load and parse Business_Goals.md

**Returns**:
```python
{
    "fiscal_year": int,
    "current_quarter": str,  # "Q1 2026"
    "quarterly_target": Decimal,
    "annual_target": Decimal,
    "currency": str,  # "USD"
    "last_updated": datetime
}
```

**Raises**:
- `FileNotFoundError` if Business_Goals.md missing
- `ValueError` if YAML front-matter invalid

---

#### `load_transactions(vault_path: Path) -> list[dict]`

**Description**: Load and parse Bank_Transactions.md table

**Returns**:
```python
[
    {
        "transaction_id": str,
        "date": date,
        "amount": Decimal,
        "category": str,  # "revenue" | "expense"
        "description": str,
        "synced_to_odoo": bool,
        "odoo_entry_id": int | None,
        "sync_error": str | None
    },
    ...
]
```

**Raises**:
- `FileNotFoundError` if Bank_Transactions.md missing
- `ValueError` if table format invalid

---

#### `calculate_revenue_status(actual: Decimal, target: Decimal, start_date: date, end_date: date, current_date: date) -> dict`

**Description**: Compute revenue progress status

**Parameters**:
- `actual`: Actual revenue achieved
- `target`: Target revenue for period
- `start_date`: Period start (e.g., Q1 start)
- `end_date`: Period end (e.g., Q1 end)
- `current_date`: Current date for pro-rata calculation

**Returns**:
```python
{
    "status": str,  # "on-track" | "at-risk" | "behind"
    "actual_pct": float,  # percentage of target achieved
    "expected_pct": float,  # expected based on time elapsed
    "variance_pct": float  # actual_pct - expected_pct
}
```

---

#### `update_dashboard_revenue(vault: Vault, goals: dict, transactions: list[dict]) -> None`

**Description**: Update Dashboard.md with revenue metrics

**Side Effects**: Writes to `/AI_Employee_Vault/Dashboard.md`

**Parameters**:
- `vault`: Vault instance
- `goals`: Output from `load_business_goals()`
- `transactions`: Output from `load_transactions()`

---

## Module: ceo_briefing.py

**Location**: `phase-3-gold/orchestrator/ceo_briefing.py`

**Purpose**: Generate Monday Morning CEO Briefing

### Functions

#### `should_generate_briefing(now: datetime, vault_path: Path) -> bool`

**Description**: Check if briefing should be generated now

**Returns**: `True` if (1) Monday, (2) >= 8 AM, (3) briefing doesn't exist for this week

---

#### `get_week_boundaries(date: date) -> tuple[date, date]`

**Description**: Get Monday-Sunday boundaries for given date

**Returns**: `(week_start, week_end)` where week_start is Monday

---

#### `analyze_revenue(vault_path: Path, week_start: date, week_end: date) -> dict`

**Description**: Analyze revenue for the week

**Returns**:
```python
{
    "week_revenue": Decimal,
    "week_target": Decimal,
    "qtd_revenue": Decimal,
    "qtd_target": Decimal,
    "ytd_revenue": Decimal,
    "ytd_target": Decimal,
    "week_status": str,  # "on-track" | "at-risk" | "behind"
    "qtd_status": str,
    "ytd_status": str
}
```

---

#### `analyze_task_velocity(vault_path: Path, week_start: date, week_end: date) -> dict`

**Description**: Analyze task completion metrics for the week

**Returns**:
```python
{
    "total_completed": int,
    "avg_duration_hours": float,
    "bottlenecks": [("task_name", duration_hours), ...],  # >48h, sorted desc
    "fastest_tasks": [("task_name", duration_hours), ...]  # sorted asc
}
```

---

#### `analyze_weekly_costs(vault_path: Path, week_start: date, week_end: date) -> dict`

**Description**: Analyze Claude API costs for the week

**Returns**:
```python
{
    "total_cost_usd": float,
    "total_tokens": int,
    "call_count": int,
    "avg_tokens_per_call": float,
    "recommendations": [str, ...]  # cost-saving suggestions
}
```

---

#### `generate_briefing(vault: Vault, week_start: date) -> Path`

**Description**: Generate and write CEO briefing file

**Returns**: Path to created briefing file

**Side Effects**: Writes to `/AI_Employee_Vault/Briefings/BRIEFING_<date>.md`

---

## Module: odoo_sync.py

**Location**: `phase-3-gold/orchestrator/odoo_sync.py`

**Purpose**: Sync transactions to Odoo via MCP

### Functions

#### `is_odoo_enabled() -> bool`

**Description**: Check if Odoo integration is enabled via .env

**Returns**: `True` if `ODOO_ENABLED=true` in .env

---

#### `sync_transaction_to_odoo(transaction: dict, vault: Vault) -> dict`

**Description**: Sync a single transaction to Odoo

**Parameters**:
- `transaction`: Transaction dict from `load_transactions()`
- `vault`: Vault instance

**Returns**:
```python
{
    "status": str,  # "success" | "failed" | "skipped"
    "odoo_entry_id": int | None,
    "error": str | None
}
```

**Side Effects**:
- Calls odoo-mcp MCP tool
- Updates Bank_Transactions.md (sets Synced to Odoo, Odoo Entry ID, Sync Error)
- Logs to audit.jsonl

---

#### `sync_all_unsynced_transactions(vault: Vault) -> dict`

**Description**: Sync all transactions with `synced_to_odoo == false`

**Returns**:
```python
{
    "synced_count": int,
    "failed_count": int,
    "skipped_count": int,
    "errors": [str, ...]
}
```

---

## Module: enhanced_loop.py

**Location**: `phase-3-gold/orchestrator/enhanced_loop.py`

**Purpose**: Enhanced orchestrator loop with file-movement completion

### Classes

#### `class TaskStateMachine`

**Purpose**: Track task state through loop steps

**Methods**:

```python
def __init__(self, task_file: Path):
    """Initialize state machine for task."""
    
def transition(self, new_state: str) -> None:
    """Transition to new state with logging."""
    
def handle_action_failure(self, error: str) -> str:
    """Handle ACT step failure. Returns 'RETRY' or 'GIVE_UP'."""
    
def wait_for_approval(self, vault: Vault, timeout_hours: int = 24) -> str:
    """Poll for approval. Returns 'APPROVED' | 'REJECTED' | 'TIMEOUT'."""
    
@property
def is_terminal(self) -> bool:
    """Return True if state is COMPLETED or FAILED."""
```

**States**: PENDING, PLANNING, PLANNED, DECIDING, AWAITING_APPROVAL, APPROVED, ACTING, RETRYING, COMPLETED, FAILED

---

### Functions

#### `run_enhanced_loop(vault: Vault) -> None`

**Description**: Run orchestrator loop with file-movement completion

**Algorithm**:
1. WATCH: Get pending tasks
2. Pick highest priority task
3. Create TaskStateMachine
4. Loop until task.is_terminal:
   - READ → PLAN → DECIDE → GATE → ACT → WRITE
   - Handle retries and approvals
5. Log completion
6. Pick next task or exit

---

## Module: watchdog.py

**Location**: `phase-3-gold/watchdog.py` (top-level entry point)

**Purpose**: Monitor and restart crashed sentinels

### Classes

#### `class SentinelMonitor`

**Purpose**: Monitor a single sentinel process

**Attributes**:
```python
name: str                    # "gmail_watcher" | "approval_watcher"
pid: int                     # Current process ID
pid_file: Path               # Path to PID file
start_command: list[str]     # Command to start process
restart_count: int           # Number of restarts
last_restart: datetime | None
crash_loop_disabled: bool
status: str                  # "running" | "dead" | "zombie" | "disabled"
```

**Methods**:
```python
def is_alive(self) -> bool:
    """Check if process is alive via /proc."""
    
def restart(self) -> None:
    """Kill zombie and spawn new process."""
    
def is_crash_loop(self) -> bool:
    """Return True if >5 restarts in 10 minutes."""
```

---

### Functions

#### `load_watchdog_state(vault_path: Path) -> dict[str, SentinelMonitor]`

**Description**: Load watchdog state from JSON

**Returns**: Dict mapping sentinel name to SentinelMonitor instance

---

#### `save_watchdog_state(vault_path: Path, monitors: dict[str, SentinelMonitor]) -> None`

**Description**: Save watchdog state to JSON

---

#### `run_watchdog_loop(vault_path: Path) -> None`

**Description**: Main watchdog loop (runs every 60 seconds)

**Algorithm**:
1. Load state
2. For each sentinel:
   - Check if alive
   - If dead: restart (unless crash loop detected)
   - Update state
3. Save state
4. Sleep 60 seconds
5. Repeat

---

## Module: audit_logger.py

**Location**: `phase-3-gold/orchestrator/audit_logger.py`

**Purpose**: Structured audit logging

### Classes

#### `class AuditLogger`

**Purpose**: Append-only audit log writer

**Methods**:

```python
def __init__(self, vault_path: Path):
    """Initialize logger."""
    
def log(
    self,
    action: str,
    target: str,
    outcome: str,
    error: str | None = None,
    metadata: dict | None = None
) -> None:
    """Append audit entry to log."""
    
@staticmethod
def rotate_if_needed(vault_path: Path) -> None:
    """Rotate audit.jsonl if >100MB."""
```

---

### Functions

#### `track_claude_usage(func: Callable) -> Callable`

**Description**: Decorator to log Claude API token usage

**Usage**:
```python
@track_claude_usage
def reason(task_content: str, plan: dict) -> dict:
    response = client.messages.create(...)
    return response
```

**Side Effects**: Appends to `claude-usage.jsonl`

---

## Module Integration

### Import Dependencies

```
orchestrator.py (Phase 2)
    ↓ imports
business_intelligence.py
ceo_briefing.py
odoo_sync.py
enhanced_loop.py
audit_logger.py

watchdog.py (standalone)
    ↓ monitors
gmail_watcher.py (Phase 2)
approval_watcher.py (Phase 2)
```

### Shared Dependencies

All modules depend on:
- `vault.py` (Phase 2 Vault class)
- `pathlib.Path` (standard library)
- `datetime` (standard library)
- `decimal.Decimal` (for monetary precision)

### Optional Dependencies

- `odoo_sync.py`: Requires `anthropic` (for MCP tool calls)
- `watchdog.py`: Requires `psutil` (optional, fallback to /proc on Linux)

---

## Error Handling Contract

**All public functions MUST**:
1. Log errors to `vault.log()` before raising
2. Use typed exceptions (FileNotFoundError, ValueError, RuntimeError)
3. Never swallow exceptions silently
4. Document all raised exceptions in docstrings

**Example**:
```python
def load_business_goals(vault_path: Path) -> dict:
    """
    Load Business_Goals.md.
    
    Raises:
        FileNotFoundError: If Business_Goals.md does not exist
        ValueError: If YAML front-matter is invalid
    """
    goals_file = vault_path / "Business_Goals.md"
    if not goals_file.exists():
        vault.log(f"ERROR: Business_Goals.md not found at {goals_file}")
        raise FileNotFoundError(f"Business_Goals.md missing")
    
    # ... parsing logic ...
```

---

## Testing Interfaces

**Each module MUST provide**:
1. Example usage in docstrings
2. Sample input/output in comments
3. Edge case handling documentation

**Example**:
```python
def calculate_revenue_status(...) -> dict:
    """
    Calculate revenue status.
    
    Examples:
        # On-track scenario (16% of time, 16% of target)
        >>> calculate_revenue_status(
        ...     actual=Decimal("8000"),
        ...     target=Decimal("50000"),
        ...     start_date=date(2026, 1, 1),
        ...     end_date=date(2026, 3, 31),
        ...     current_date=date(2026, 1, 15)
        ... )
        {'status': 'on-track', 'actual_pct': 16.0, 'expected_pct': 16.4, 'variance_pct': -0.4}
        
        # Behind scenario (5% of target, 17% of time)
        >>> calculate_revenue_status(
        ...     actual=Decimal("10000"),
        ...     target=Decimal("200000"),
        ...     start_date=date(2026, 1, 1),
        ...     end_date=date(2026, 12, 31),
        ...     current_date=date(2026, 3, 1)
        ... )
        {'status': 'behind', 'actual_pct': 5.0, 'expected_pct': 16.7, 'variance_pct': -11.7}
    """
```

---

## Version Compatibility

**Phase 3 modules MUST**:
- Import Phase 2 modules without modification
- Extend Phase 2 schemas (not replace)
- Maintain backward compatibility with Phase 2 vault files

**Phase 2 → Phase 3 Migration**:
- No breaking changes to existing APIs
- New modules are additive
- Phase 2 orchestrator continues to work if Phase 3 modules not invoked
