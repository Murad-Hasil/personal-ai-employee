# Implementation Plan: Phase 3 Gold Tier Final Completion

**Branch**: `005-phase3-gold-completion` | **Date**: 2026-02-28 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `specs/005-phase3-gold-completion/spec.md`

---

## Summary

Close all remaining gaps in the Phase 3 Gold Tier to deliver a fully autonomous invoice processing loop. The existing scaffolding is partially broken: client name extraction fails for natural-language requests, the invoice watcher is not registered in the orchestrator, the financial health dashboard module does not exist, and the orchestrator lacks production-grade startup validation and concurrency safety. This plan fixes each gap in isolation using the existing `OdooClient`, `partner_matcher`, and vault utilities as stable foundations.

---

## Technical Context

**Language/Version**: Python 3.12 (pinned via `uv python pin 3.12`)
**Primary Dependencies**: `watchdog` (file monitoring), `python-dateutil` (date parsing), `python-dotenv` (env loading), `fcntl` (stdlib, Linux file locking)
**Storage**: Local Obsidian Vault (`/AI_Employee_Vault/`) — Markdown + YAML front-matter; Odoo via XML-RPC
**Testing**: Manual smoke tests (drop file → verify output); automated unit tests for regex patterns via pytest
**Target Platform**: Linux/WSL (local-first, fcntl-based locking)
**Project Type**: Single — all changes within `phase-3-gold/`
**Performance Goals**: Invoice draft created within 30 seconds of file drop (SC-001); Dashboard.md updated within 5 seconds of `fetch_financial_health.py` run (SC-005)
**Constraints**: 200-line limit per file; no new external dependencies without uv; all secrets in `.env` only

---

## Constitution Check

*GATE: Must pass before implementation begins.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Four-Layer Architecture | ✅ PASS | Watchers only relay, no decisions. Decisions in skills. OdooClient is the Hand. |
| II. Local-First Data Sovereignty | ✅ PASS | All state in Vault Markdown files. Odoo is secondary system, not source of truth. |
| III. Secrets Hygiene | ✅ PASS | All credentials from `.env`. `log_sanitizer.py` ensures no credential leaks to logs. |
| IV. HITL Safety Gate | ✅ PASS | Draft invoice → `/Pending_Approval/` approval request → human approves → existing confirmation flow executes. No auto-confirm. |
| V. Modular Agent Skills | ✅ PASS | Each new file has exactly one responsibility. 200-line limit enforced. |
| VI. Ralph Wiggum Loop | ✅ PASS | Watch (watcher) → Read (extractor) → Decide (draft creation) → Act (Odoo) → Write (vault) → Loop |

**GATE PASSED** — No violations.

---

## Project Structure

### Documentation (this feature)

```text
specs/005-phase3-gold-completion/
├── plan.md              # This file
├── research.md          # Phase 0 findings
├── data-model.md        # Entity definitions and state machines
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (/sp.tasks — not yet generated)
```

### Source Code (phase-3-gold/)

```text
phase-3-gold/
├── orchestrator/
│   └── watchdog_loop.py          # MODIFY: add validate_startup(), register InvoiceRequestWatcher
├── watchers/
│   └── invoice_request_watcher.py  # MODIFY: fix function name, graceful degradation, 200-line check
├── skills/
│   ├── extract_invoice_details.py  # MODIFY: add client name regex patterns
│   ├── fetch_financial_health.py   # CREATE: new module
│   └── generate_approval_request.py # VERIFY: YAML front-matter matches FR-007
├── utils/
│   ├── bank_transactions_helper.py # MODIFY: add fcntl file locking to add_transaction_row
│   └── log_sanitizer.py            # CREATE: credential scrubber
└── social/
    ├── test_session.py             # DELETE
    ├── test_manual.py              # DELETE
    ├── test_session_check.py       # DELETE
    ├── diagnose_selectors.py       # DELETE
    └── phase-3-gold/               # DELETE (entire nested duplicate)
```

**Root status docs to DELETE** (phase-3-gold/):
- `IMPLEMENTATION_SUMMARY.md`
- `PHASE3_COMPLETION_SUMMARY.md`
- `US2_IMPLEMENTATION_STATUS.md`
- `US2_IMPLEMENTATION_COMPLETE.md`
- `ODOO_INTEGRATION_COMPLETE.md`

---

## Implementation Sequence

The tasks are ordered by dependency. Each group can be parallelized internally but must not begin until prerequisite groups are complete.

---

### Group A — Cleanup (No Dependencies)

**Rationale**: Remove stale files first to eliminate confusion during implementation. Zero risk to running code.

**A1 — Delete social test/diagnostic files**
- Delete: `phase-3-gold/social/test_session.py`
- Delete: `phase-3-gold/social/test_manual.py`
- Delete: `phase-3-gold/social/test_session_check.py`
- Delete: `phase-3-gold/social/diagnose_selectors.py`
- Acceptance: `find phase-3-gold/social -name "test_*.py" -o -name "diagnose_*.py"` returns empty.

**A2 — Remove duplicate nested directory**
- Delete: `phase-3-gold/social/phase-3-gold/` (entire subtree)
- Acceptance: Directory does not exist.

**A3 — Remove root status documents**
- Delete: `IMPLEMENTATION_SUMMARY.md`, `PHASE3_COMPLETION_SUMMARY.md`, `US2_IMPLEMENTATION_STATUS.md`, `US2_IMPLEMENTATION_COMPLETE.md`, `ODOO_INTEGRATION_COMPLETE.md` from `phase-3-gold/` root.
- Keep: `SETUP_GUIDE.md`
- Acceptance: `ls phase-3-gold/*.md` shows only `SETUP_GUIDE.md` (and `README.md` if present).

---

### Group B — Foundation Fixes (No Dependencies)

**Rationale**: Fix the two isolated bugs that affect US1 but have no inter-dependencies.

**B1 — Fix client name extraction in extract_invoice_details.py**

*Problem*: `extract_client_name()` does not match `"Please invoice Ali Khan for $1500"`.

*Implementation*:
1. Open `phase-3-gold/skills/extract_invoice_details.py`.
2. In `extract_client_name(text, sender_info)`, add four new regex patterns as **first priority** before existing patterns:
   ```python
   patterns = [
       r"(?:please\s+)?invoice\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for",
       r"bill\s+(?:to\s+)?([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for",
       r"send\s+(?:an?\s+)?invoice\s+to\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)",
       r"charge\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for",
       # ... existing patterns below ...
   ]
   ```
3. Confirm file stays under 200 lines after change.
4. **Acceptance test**: `extract_client_name("Please invoice Ali Khan for $1500 USD for consulting", {})` → `"Ali Khan"`.

**B2 — Create log_sanitizer.py**

*Implementation*:
1. Create `phase-3-gold/utils/log_sanitizer.py` (< 50 lines).
2. On module load, read `ODOO_PASSWORD`, `ODOO_USER` from env.
3. Implement `sanitize(msg: str) -> str` — replaces credential substrings with `"***"`.
4. Export `SanitizingFilter(logging.Filter)` that calls `sanitize` on every log record's `getMessage()`.
5. In `watchdog_loop.py` startup, register `SanitizingFilter` on the root logger.
6. **Acceptance test**: Log a string containing the actual ODOO_PASSWORD value → verify grep of log file returns zero matches for the password value.

---

### Group C — File Locking (Depends on: B1 complete)

**C1 — Add fcntl file locking to bank_transactions_helper.py**

*Implementation*:
1. Open `phase-3-gold/utils/bank_transactions_helper.py`.
2. Add `import fcntl, time` to imports.
3. Create internal helper `_acquire_lock(file_obj, timeout=10.0)`:
   - Retry loop with 0.1s sleep intervals.
   - Raises `TimeoutError("Bank_Transactions.md lock timeout after 10s")` if deadline exceeded.
4. Wrap the file-write block in `add_transaction_row` with `_acquire_lock` / `fcntl.LOCK_UN` in `finally`.
5. On `TimeoutError`, caller (invoice_request_watcher) must create `/Needs_Action/LOCK_ERROR_{ts}.md`.
6. Confirm file stays under 200 lines. If it exceeds 200, extract `_acquire_lock` and internal parsers to `bank_transactions_internals.py`.
7. **Acceptance test**: Run two concurrent writes (threading.Thread × 2) — verify both rows appear correctly in `Bank_Transactions.md` with no data corruption.

---

### Group D — US1 Core Flow (Depends on: B1, C1 complete)

**D1 — Fix invoice_request_watcher.py function name and 200-line compliance**

*Implementation*:
1. Open `phase-3-gold/watchers/invoice_request_watcher.py`.
2. Find all calls to `add_transaction_entry` → rename to `add_transaction_row`.
3. Verify import: `from utils.bank_transactions_helper import add_transaction_row`.
4. Check file line count. If > 200 lines:
   - Extract `extract_sender_info()` and `create_error_notification()` to `watchers/invoice_watcher_helpers.py`.
   - Keep `InvoiceRequestHandler` and `start_invoice_request_watcher` in main file.
5. **Acceptance test**: Import succeeds without `ImportError`. File ≤ 200 lines.

**D2 — Add graceful Odoo degradation to invoice_request_watcher.py**

*Implementation* (in `process_invoice_request`):
1. Wrap the `create_draft_invoice()` call in `try/except (xmlrpc.client.Fault, ConnectionError, OSError) as e`.
2. On exception:
   - Log error (via sanitized logger).
   - Write `/Needs_Action/ODOO_OFFLINE_{timestamp}.md` with content: original request file name, error message, timestamp, remediation instructions.
   - **Do NOT move original file to `/Done/`** — preserve it for retry.
   - `return` from `process_invoice_request` without raising.
3. Orchestrator loop continues uninterrupted.
4. **Acceptance test**: With Odoo URL set to `http://localhost:99999` (unreachable), drop invoice file → verify `ODOO_OFFLINE_*.md` created in `/Needs_Action/`, original file preserved, orchestrator still running.

**D3 — Register InvoiceRequestWatcher in watchdog_loop.py**

*Implementation* (in `run_watchdog_loop`):
1. Add import: `from watchers.invoice_request_watcher import start_invoice_request_watcher`.
2. After `validate_startup()` passes, call `start_invoice_request_watcher(vault_path)`.
3. Store returned observer reference and add `invoice_observer.stop()` to shutdown cleanup alongside existing `approval_observer.stop()`.
4. Log: `[STARTUP] InvoiceRequestWatcher active on /Needs_Action/`.
5. Verify file stays ≤ 200 lines after change.
6. **Acceptance test**: Start orchestrator → drop invoice file into `/Needs_Action/` → verify draft appears in Odoo and approval file in `/Pending_Approval/` within 30 seconds.

---

### Group E — Phase 7: Financial Health (Depends on: B2 complete)

**E1 — Create fetch_financial_health.py**

*File*: `phase-3-gold/skills/fetch_financial_health.py` (new, ≤ 200 lines)

*Implementation*:
1. **Query function** `query_open_invoices(odoo_client) → list[dict]`:
   - Domain: `[('state','=','posted'), ('move_type','=','out_invoice'), ('payment_state','in',['not_paid','in_payment'])]`
   - Fields: `['name','partner_id','amount_residual','invoice_date_due','currency_id']`
   - Returns list of invoice dicts or raises on connection error.

2. **Aggregate function** `aggregate_health(invoices) → dict`:
   - `total_unpaid`: sum of `amount_residual`
   - `open_invoices`: `len(invoices)`
   - `overdue_clients`: invoices where `invoice_date_due < today`, sorted by date asc, top 5, formatted as `[{name, amount, days_overdue}]`
   - `last_updated`: `datetime.now().isoformat()`

3. **Dashboard update function** `update_dashboard_section(health_data, vault_path) → None`:
   - Read `Dashboard.md` fully.
   - Find `<!-- FINANCIAL_HEALTH_START -->` ... `<!-- FINANCIAL_HEALTH_END -->` markers.
   - Replace content between markers with rendered health summary (markdown table + totals).
   - If markers not found: append the full section at end of file.
   - Write back atomically (write temp file, `os.replace` for atomic swap).

4. **Entry point** `fetch_financial_health(vault_path) → bool`:
   - Loads OdooClient from env.
   - Calls query → aggregate → update_dashboard_section.
   - On any exception: log error via sanitized logger, create `/Needs_Action/ODOO_OFFLINE_HEALTH_{ts}.md`, return `False`.
   - On success: return `True`.

5. **Acceptance test**: With 3 open Odoo invoices totalling $4,500, run `fetch_financial_health(vault_path)` → verify `Dashboard.md` shows correct totals and `last_updated` within 5 seconds of execution.

---

### Group F — Phase 8: Startup Validation (Depends on: B2 complete)

**F1 — Enhance validate_startup() in watchdog_loop.py**

*Implementation*:
1. Add `validate_startup(vault_path) -> None` function (or extend existing validation logic):
   - **Step 1 — Env vars**: Check `ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_PASSWORD`, `VAULT_PATH` are all set and non-empty. On failure: collect missing var names → write `STARTUP_ERROR_{ts}.md` → `sys.exit(1)`.
   - **Step 2 — Vault dirs**: Call existing `validate_vault_directories(vault_path)`. On `RuntimeError`: write error file → `sys.exit(1)`.
   - **Step 3 — Odoo auth**: Call existing `health_check_odoo_connection()`. On `False` return: write error file → `sys.exit(1)`.

2. **STARTUP_ERROR_{ts}.md format**:
   ```markdown
   ---
   type: startup_error
   timestamp: <ISO>
   error_type: <missing_env|vault_missing|odoo_auth_failed>
   ---
   # AI Employee Startup Error

   **Error**: <description>

   ## Remediation Steps
   1. <actionable step>
   2. Check `.env` file contains all required variables.
   3. Verify Odoo is running at ODOO_URL.
   ```

3. Register `SanitizingFilter` (from B2) on root logger before any validation runs.
4. Verify file stays ≤ 200 lines. If not, move `validate_startup` to `orchestrator/startup_validator.py`.
5. **Acceptance test**: Start with missing `ODOO_PASSWORD` → verify `STARTUP_ERROR_*.md` in `/Needs_Action/`, exit code = 1, no traceback visible.

---

### Group G — Verification (Depends on: All groups complete)

**G1 — Verify generate_approval_request.py FR-007 compliance**

*Implementation*:
1. Read `phase-3-gold/skills/generate_approval_request.py`.
2. Verify YAML front-matter includes all required fields per FR-007: `type`, `odoo_invoice_id`, `odoo_invoice_url`, `client_name`, `amount`, `currency`, `description`, `due_date`, `source_channel`, `request_date`, `approval_status: pending`, `needs_review` list.
3. If any field is missing, add it.
4. Verify `needs_review` field is a YAML list populated from `ExtractedInvoiceDetails.needs_review`.
5. **Acceptance test**: Drop invoice file with missing client name → verify approval request file has `approval_status: pending` and `needs_review` contains `"missing client name"`.

**G2 — End-to-end US1 smoke test**

*Manual test* (acceptance criteria from spec SC-001, SC-002):
1. Drop `"Please invoice Raza Khan for $2,000 for consulting, due March 1st"` as `.md` file in `/Needs_Action/`.
2. Wait ≤ 30 seconds.
3. Verify: (a) Odoo draft invoice exists with amount=2000, description="consulting", partner matched to "Raza Khan"; (b) `/Pending_Approval/INVOICE_REQUEST_*.md` exists with correct YAML; (c) `Bank_Transactions.md` has new row with `status: pending_approval`.

**G3 — Security audit**

*Checklist* (acceptance criteria SC-007):
1. Run orchestrator for 60 seconds with valid credentials.
2. `grep -c "$ODOO_PASSWORD" phase-3-gold/orchestrator/odoo-integration.log` → must return `0`.
3. Check all files in `/Needs_Action/` — no credential values present.
4. Verify `.gitignore` covers `AI_Employee_Vault/`, `.env`, `*-session/`, `*.log`.

---

## Complexity Tracking

No constitution violations. All new files are single-responsibility and ≤ 200 lines. Existing files that grow beyond 200 lines after modification will be split per the plan above.

---

## ADR Candidates

📋 **Architectural decision detected**: Dashboard section update strategy (delimited markers vs. full-file overwrite) — impacts data safety on Odoo failure. Document? Run `/sp.adr dashboard-update-strategy`

📋 **Architectural decision detected**: `fcntl.flock` advisory locking for concurrent vault writes — locks out Windows compatibility per local-first constraint. Document? Run `/sp.adr bank-transactions-file-locking`
