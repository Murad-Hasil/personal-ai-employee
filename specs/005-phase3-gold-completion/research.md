# Phase 0 Research: Phase 3 Gold Tier Final Completion

**Generated**: 2026-02-28 | **Feature**: 005-phase3-gold-completion

---

## Investigation Method

Before writing the plan, the existing `phase-3-gold/` codebase was smoke-tested and read directly. All findings below are derived from actual file inspection, not assumptions.

---

## Finding 1: US1 — What Is Actually Broken

### 1a. Client Name Extraction Gap

**File**: `phase-3-gold/skills/extract_invoice_details.py`

**Decision**: Add "invoice [Name] for" as the first-priority regex pattern in `extract_client_name`.

**Root Cause**: The current function has two extraction paths:
- Priority 1: `sender_info.get('name')` — works only when the file has YAML front-matter with a `sender_name` field.
- Priority 2: "from/client/customer:" patterns.

Neither path handles the natural-language pattern `"Please invoice Ali Khan for $1500"`. The pattern `invoice\s+([A-Z][a-zA-Z\s]+?)\s+for` is missing entirely.

**Regex patterns to add** (in priority order):
```
r"(?:please\s+)?invoice\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for"
r"bill\s+(?:to\s+)?([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for"
r"send\s+(?:an?\s+)?invoice\s+to\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)"
r"charge\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for"
```

**Rationale**: These patterns match the four natural business phrases in FR-002. Named-entity recognition libraries (spaCy) were considered but rejected — they add a large dependency, require model downloads, and provide no accuracy advantage over targeted regex for the narrow `"invoice [ProperNoun] for"` domain.

**Alternatives considered**: spaCy NER, NLTK chunking — rejected (dependency weight vs. targeted accuracy tradeoff).

---

### 1b. Function Name Mismatch

**Files**: `phase-3-gold/utils/bank_transactions_helper.py`, `phase-3-gold/watchers/invoice_request_watcher.py`

**Decision**: Verify the import in `invoice_request_watcher.py` and standardize on `add_transaction_row`.

**Finding**: `bank_transactions_helper.py` exports `add_transaction_row`. The spec identified a possible call to `add_transaction_entry` in the watcher. Exact import line must be verified during tasks and corrected if mismatched.

---

### 1c. Watcher Not Registered in Orchestrator

**File**: `phase-3-gold/orchestrator/watchdog_loop.py`

**Finding**: `run_watchdog_loop` starts `ApprovalListener` (for `/Approved/`) and monitors three sentinels (gmail_watcher, approval_watcher, whatsapp_watcher). It does **not** start `InvoiceRequestWatcher` for `/Needs_Action/`.

**Decision**: Instantiate `InvoiceRequestWatcher` inside `run_watchdog_loop` and start a second `Observer` for `/Needs_Action/`. Register it alongside the ApprovalListener observer so both run concurrently.

---

## Finding 2: Phase 7 — fetch_financial_health.py Does Not Exist

**Decision**: Create `phase-3-gold/skills/fetch_financial_health.py` (new file, max 200 lines).

**Odoo query pattern**:
```
account.move domain: [('state','=','posted'), ('move_type','=','out_invoice'), ('payment_state','in',['not_paid','in_payment'])]
Fields: ['name','partner_id','amount_residual','invoice_date_due','currency_id']
```

**Dashboard.md update strategy**: Use a delimited section (HTML comment markers `<!-- FINANCIAL_HEALTH_START -->` / `<!-- FINANCIAL_HEALTH_END -->`) rather than overwriting the entire file. This preserves all other Dashboard content.

**On Odoo failure**: Do NOT write to Dashboard.md. Append a `[ERROR: timestamp]` line to a `/Logs/financial-health.log` and create `/Needs_Action/ODOO_OFFLINE_HEALTH_{timestamp}.md`.

**Rationale**: Delimited-section update is safer than full-file rewrite (FR-013). Odoo query fields are minimal — only what's needed for FR-012.

---

## Finding 3: Phase 8 — Startup Validation Gaps

**File**: `phase-3-gold/orchestrator/watchdog_loop.py` (124 lines — within limit)

**Finding**: Functions `validate_vault_directories` and `health_check_odoo_connection` already exist. However:
- They do not write `/Needs_Action/STARTUP_ERROR_*.md` on failure (FR-015).
- They do not validate required `.env` variable presence (FR-014).
- `health_check_odoo_connection` returns bool but does not exit cleanly on failure.

**Decision**: Wrap the startup sequence in a `validate_startup()` function that:
1. Checks all required env vars are set (ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD, VAULT_PATH).
2. Calls existing `validate_vault_directories`.
3. Calls existing `health_check_odoo_connection`.
4. On any failure: writes `STARTUP_ERROR_{timestamp}.md` to `/Needs_Action/` with remediation steps, then calls `sys.exit(1)`.

---

## Finding 4: File Locking Strategy

**File**: `phase-3-gold/utils/bank_transactions_helper.py` (within 200-line limit)

**Decision**: Implement `fcntl.flock` exclusive locking in `add_transaction_row`.

**Implementation pattern**:
```python
import fcntl, time

def _locked_write(file_path, write_fn):
    deadline = time.monotonic() + 10.0  # 10s timeout per FR-017
    with open(file_path, 'r+') as f:
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise TimeoutError("Bank_Transactions.md lock timeout")
                time.sleep(0.1)
        try:
            write_fn(f)
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
```

**Rationale**: `fcntl.flock` is the standard Linux/WSL advisory lock (FR-017). `LOCK_NB` (non-blocking) + sleep/retry gives precise timeout control. On timeout, raise `TimeoutError` so the caller can create a `/Needs_Action/` notification (FR-017 edge case). Windows compatibility is out of scope per constitution.

---

## Finding 5: Log Sanitization

**Decision**: Create `phase-3-gold/utils/log_sanitizer.py` — a single-responsibility module under 50 lines.

**Strategy**:
1. On module import, read credential values from env vars.
2. Export `sanitize(msg: str) -> str` — replaces credential substrings with `***`.
3. Register as a `logging.Filter` on the root logger so all log writes are automatically sanitized.

**Patterns to scrub**: `ODOO_PASSWORD` value, `ODOO_USER` value (if it looks like an email), any `session_uid` integer (8+ digit int that appears after XML-RPC auth response).

**Rationale**: Filter-based approach is transparent — no call sites need modification. Credentials are only known at runtime so values (not patterns) are what get scrubbed.

---

## Finding 6: Cleanup Inventory

Files confirmed to exist and marked for deletion:

**Social test/diagnostic files** (`phase-3-gold/social/`):
- `test_session.py`
- `test_manual.py`
- `test_session_check.py`
- `diagnose_selectors.py`

**Duplicate directory**:
- `phase-3-gold/social/phase-3-gold/` (entire nested tree)

**Status documents** (`phase-3-gold/` root):
- `IMPLEMENTATION_SUMMARY.md`
- `PHASE3_COMPLETION_SUMMARY.md`
- `US2_IMPLEMENTATION_STATUS.md`
- `US2_IMPLEMENTATION_COMPLETE.md`
- `ODOO_INTEGRATION_COMPLETE.md`

**Keep**: `SETUP_GUIDE.md` (operational documentation, not a status doc).

---

## Finding 7: Constitution 200-Line Compliance

Files to be modified and their current line counts:
- `watchdog_loop.py`: 124 lines ✅ (will grow, monitor)
- `bank_transactions_helper.py`: ~200+ bytes, needs line count check
- `extract_invoice_details.py`: needs line count check
- `invoice_request_watcher.py`: ~260+ lines (likely over limit — may need split)

**Decision**: If any modified file exceeds 200 lines after changes, split into a `*_helpers.py` sub-module containing pure functions, keeping the main file as orchestration-only.
