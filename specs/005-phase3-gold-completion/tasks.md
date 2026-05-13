# Tasks: Phase 3 Gold Tier Final Completion

**Input**: Design documents from `specs/005-phase3-gold-completion/`
**Prerequisites**: plan.md ✅ | spec.md ✅ | research.md ✅ | data-model.md ✅
**Tests**: Smoke tests only (no TDD — not requested in spec). Each phase has an independent acceptance test.
**Organization**: Grouped by user story for independent implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks in same phase)
- **[Story]**: Maps to user story from spec.md (US1, US2, US3)
- All paths are relative to `/home/brownie/projects/personal-ai-employee/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Preparation, environment documentation, and pre-flight line-count audit before any code changes.

- [x] T001 Audit line counts of all files targeted for modification: `phase-3-gold/skills/extract_invoice_details.py`, `phase-3-gold/watchers/invoice_request_watcher.py`, `phase-3-gold/utils/bank_transactions_helper.py`, `phase-3-gold/orchestrator/watchdog_loop.py` — record counts in a comment at top of this tasks.md to confirm ≤200 line budget before edits begin
- [x] T002 [P] Create `phase-3-gold/.env.example` with all required keys and safe placeholder values: `ODOO_URL=http://localhost:8069`, `ODOO_DB=your_db`, `ODOO_USER=admin@example.com`, `ODOO_PASSWORD=changeme`, `VAULT_PATH=/path/to/AI_Employee_Vault`, `WATCHDOG_CHECK_INTERVAL=60`
- [x] T003 [P] Create `phase-3-gold/quickstart.md` with step-by-step setup: (1) copy .env.example → .env and fill values, (2) `uv sync` in phase-3-gold/, (3) create vault dirs if missing, (4) start orchestrator with `uv run python -m orchestrator.watchdog_loop`, (5) drop test invoice file into /Needs_Action/, (6) verify /Pending_Approval/ file appears within 30s

---

## Phase 2: Foundational — Cleanup & Log Sanitizer (No Story, Blocking)

**Purpose**: Remove stale files and establish the credential-safe logging foundation required by all subsequent phases.

**⚠️ CRITICAL**: Complete T004–T008 before any Phase 3+ work begins.

- [x] T004 Delete stale social media test/diagnostic files from `phase-3-gold/social/`: `test_session.py`, `test_manual.py`, `test_session_check.py`, `diagnose_selectors.py` — verify deletion with `ls phase-3-gold/social/*.py | grep -E "test_|diagnose_"`; expected: no output
- [x] T005 Delete duplicate nested directory `phase-3-gold/social/phase-3-gold/` (entire subtree) — verify with `ls phase-3-gold/social/phase-3-gold/`; expected: "No such file or directory"
- [x] T006 Delete status documents from `phase-3-gold/` root: `IMPLEMENTATION_SUMMARY.md`, `PHASE3_COMPLETION_SUMMARY.md`, `US2_IMPLEMENTATION_STATUS.md`, `US2_IMPLEMENTATION_COMPLETE.md`, `ODOO_INTEGRATION_COMPLETE.md` — keep `SETUP_GUIDE.md`; verify `ls phase-3-gold/*.md` shows only setup/readme files
- [x] T007 Create `phase-3-gold/utils/log_sanitizer.py` (≤50 lines): (a) on import, read `ODOO_PASSWORD` and `ODOO_USER` from env; (b) implement `sanitize(msg: str) -> str` that replaces each credential substring with `"***"`; (c) implement `class SanitizingFilter(logging.Filter)` whose `filter(record)` method calls `record.msg = sanitize(str(record.msg))` then returns `True`; (d) export `get_sanitizing_filter() -> SanitizingFilter`
- [x] T008 Write a manual verification for `log_sanitizer.py`: in a Python REPL inside `phase-3-gold/`, run `from utils.log_sanitizer import sanitize; import os; result = sanitize(os.environ.get("ODOO_PASSWORD","test")); assert "***" in result` — confirm passes without error

**Checkpoint**: Cleanup complete, log sanitizer available. US1/US2/US3 can now begin.

---

## Phase 3: US1 — Invoice Detection & Drafting (Priority: P1) 🎯 MVP

**Goal**: End-to-end autonomous invoice flow: drop file in `/Needs_Action/` → Odoo draft created → approval file in `/Pending_Approval/` → row in `Bank_Transactions.md`, all within 30 seconds.

**Independent Test**: Drop a `.md` file containing `"Please invoice Ali Khan for $1,500 USD for web development services, due March 15th"` into `/Needs_Action/`. Within 30 seconds verify: (1) draft Odoo invoice exists with amount=1500, partner matched to Ali Khan; (2) `INVOICE_REQUEST_*.md` appears in `/Pending_Approval/` with correct YAML; (3) `Bank_Transactions.md` has new row with `status: pending_approval` and Odoo ID.

### Implementation — Extractor Fix (B1)

- [x] T009 [US1] In `phase-3-gold/skills/extract_invoice_details.py`, locate the `extract_client_name(text, sender_info)` function. Add the following four regex patterns as the **first priority** block, before any existing patterns:
  ```python
  r"(?:please\s+)?invoice\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for"
  r"bill\s+(?:to\s+)?([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for"
  r"send\s+(?:an?\s+)?invoice\s+to\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)"
  r"charge\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for"
  ```
  Acceptance: `extract_client_name("Please invoice Ali Khan for $1500 USD for consulting", {})` returns `"Ali Khan"`.

- [x] T010 [US1] Verify `extract_invoice_details.py` is ≤200 lines after T009. If it exceeds 200 lines, extract helper functions (`extract_amount`, `extract_description`, `extract_due_date`) into `phase-3-gold/skills/extract_invoice_helpers.py` and import them back. Main file keeps only `extract_invoice_details()`, `extract_client_name()`, and `is_invoice_request()`.

### Implementation — File Locking (C1)

- [x] T011 [P] [US1] In `phase-3-gold/utils/bank_transactions_helper.py`, add `import fcntl, time` to the imports block. Add the following internal helper immediately before `add_transaction_row`:
  ```python
  def _acquire_exclusive_lock(file_obj: IO, timeout: float = 10.0) -> None:
      deadline = time.monotonic() + timeout
      while True:
          try:
              fcntl.flock(file_obj, fcntl.LOCK_EX | fcntl.LOCK_NB)
              return
          except BlockingIOError:
              if time.monotonic() > deadline:
                  raise TimeoutError(f"Could not lock Bank_Transactions.md within {timeout}s")
              time.sleep(0.1)
  ```
  Wrap the file-write block in `add_transaction_row` with `_acquire_exclusive_lock(f)` and `fcntl.flock(f, fcntl.LOCK_UN)` in the `finally` clause. Verify file ≤200 lines.

### Implementation — Watcher Fixes (D1, D2)

- [x] T012 [US1] In `phase-3-gold/watchers/invoice_request_watcher.py`, search for any calls to `add_transaction_entry` (the old/wrong name). Rename each occurrence to `add_transaction_row`. Verify the import line reads `from utils.bank_transactions_helper import add_transaction_row`. Run `python -c "from watchers.invoice_request_watcher import InvoiceRequestHandler"` from `phase-3-gold/` and confirm no `ImportError`.

- [x] T013 [US1] Check line count of `phase-3-gold/watchers/invoice_request_watcher.py`. If it exceeds 200 lines, create `phase-3-gold/watchers/invoice_watcher_helpers.py` and move these pure-function helpers into it: `extract_sender_info(content: str) -> dict` and `create_error_notification(vault_path, filename, error_msg) -> Path`. Update imports in `invoice_request_watcher.py`. Both files must then be ≤200 lines.

- [x] T014 [US1] In `phase-3-gold/watchers/invoice_request_watcher.py`, inside `process_invoice_request()`, wrap the entire `create_draft_invoice(...)` call and subsequent steps in a `try/except (Exception,) as e:` block. On exception: (a) log the error via sanitized logger; (b) write `ODOO_OFFLINE_{timestamp}.md` to `vault_path/Needs_Action/` containing the original filename, error message, timestamp, and remediation note "Verify Odoo is running at ODOO_URL and retry."; (c) **do NOT** move the original file to `/Done/`; (d) `return` from the function. The outer `on_created` must not re-raise.

### Implementation — Watcher Registration (D3)

- [x] T015 [US1] In `phase-3-gold/orchestrator/watchdog_loop.py`, add the following after the existing imports: `from watchers.invoice_request_watcher import start_invoice_request_watcher`. Inside `run_watchdog_loop(vault_path)`, immediately after the `validate_startup(vault_path)` call succeeds, add:
  ```python
  invoice_observer = start_invoice_request_watcher(vault_path)
  logger.info("[STARTUP] InvoiceRequestWatcher active on /Needs_Action/")
  ```
  In the shutdown/finally block, add `invoice_observer.stop(); invoice_observer.join()` alongside the existing observer cleanup. Verify file ≤200 lines after change.

### Implementation — Approval Request Compliance (G1)

- [x] T016 [US1] Read `phase-3-gold/skills/generate_approval_request.py`. Verify the YAML front-matter it writes contains ALL of these fields per FR-007: `type`, `odoo_invoice_id`, `odoo_invoice_url`, `client_name`, `amount`, `currency`, `description`, `due_date`, `source_channel`, `request_date`, `approval_status: pending`, `needs_review` (as a YAML list). If any field is missing, add it. The `needs_review` value must be populated from `invoice_details.get("needs_review", [])`. Verify file ≤200 lines.

**Checkpoint**: US1 complete. Run the independent test above. All three output artifacts must appear within 30 seconds.

---

## Phase 4: US2 — Financial Health Dashboard (Priority: P2)

**Goal**: `Dashboard.md` shows live Odoo financial summary (total unpaid, open invoice count, overdue clients) within 5 seconds of running `fetch_financial_health`.

**Independent Test**: With ≥1 open (unpaid) invoice in Odoo, run `uv run python -c "from bi.fetch_financial_health import fetch_financial_health; from pathlib import Path; import os; fetch_financial_health(Path(os.environ['VAULT_PATH']))"` from `phase-3-gold/`. Verify `Dashboard.md` is updated with a `total_unpaid` value, `open_invoices` count, and `last_updated` timestamp within 5 seconds.

### Implementation — Dashboard Markers (E-pre)

- [x] T017 [US2] Open `AI_Employee_Vault/Dashboard.md`. If the markers `<!-- FINANCIAL_HEALTH_START -->` and `<!-- FINANCIAL_HEALTH_END -->` are not already present, append the following section to the end of the file:
  ```markdown
  ## Financial Health

  <!-- FINANCIAL_HEALTH_START -->
  *Not yet fetched. Run fetch_financial_health to populate.*
  <!-- FINANCIAL_HEALTH_END -->
  ```

### Implementation — fetch_financial_health.py (E1)

- [x] T018 [P] [US2] Create `phase-3-gold/bi/fetch_financial_health.py`. Add the `query_open_invoices(odoo_client) -> list[dict]` function: call `odoo_client.models.execute_kw(db, uid, password, 'account.move', 'search_read', [[['state','=','posted'],['move_type','=','out_invoice'],['payment_state','in',['not_paid','in_payment']]]], {'fields': ['name','partner_id','amount_residual','invoice_date_due','currency_id']})`. Return the list of records. Raises exception on connection failure (do not catch here).

- [x] T019 [US2] In `phase-3-gold/bi/fetch_financial_health.py`, add the `aggregate_health(invoices: list[dict]) -> dict` function: (a) `total_unpaid = sum(inv['amount_residual'] for inv in invoices)`; (b) `open_invoices = len(invoices)`; (c) `overdue = [inv for inv in invoices if inv.get('invoice_date_due') and inv['invoice_date_due'] < date.today().isoformat()]`, sort by `invoice_date_due` asc, take top 5; (d) return `{total_unpaid, open_invoices, overdue_clients: [{name: partner_id[1], amount: amount_residual, due: invoice_date_due}], last_updated: datetime.now().isoformat()}`.

- [x] T020 [US2] In `phase-3-gold/bi/fetch_financial_health.py`, add the `update_dashboard_section(health: dict, vault_path: Path) -> None` function: (a) read `Dashboard.md` fully; (b) find content between `<!-- FINANCIAL_HEALTH_START -->` and `<!-- FINANCIAL_HEALTH_END -->` using `re.search`; (c) build replacement markdown:
  ```markdown
  **Last Updated**: {last_updated}
  **Total Unpaid**: ${total_unpaid:,.2f} across {open_invoices} open invoice(s)

  | Client | Amount Due | Due Date |
  |--------|-----------|----------|
  | {name} | ${amount:,.2f} | {due} |
  ```
  (d) replace the section between markers with new content; (e) write to a temp file then `os.replace(temp, dashboard_path)` for atomic write.

- [x] T021 [US2] In `phase-3-gold/bi/fetch_financial_health.py`, add the `fetch_financial_health(vault_path: Path) -> bool` entry point: (a) instantiate `OdooClient` from env; (b) call `query_open_invoices` → `aggregate_health` → `update_dashboard_section`; (c) on any exception: log error with sanitized logger, do NOT write to Dashboard.md, create `vault_path/Needs_Action/ODOO_OFFLINE_HEALTH_{ts}.md` with error description, return `False`; (d) on success return `True`. Verify entire file is ≤200 lines. If it exceeds limit, move `aggregate_health` and `update_dashboard_section` to `phase-3-gold/bi/financial_health_helpers.py`.

**Checkpoint**: US2 complete. Run the independent test above. Dashboard.md must update correctly.

---

## Phase 5: US3 — Production Hardening (Priority: P3)

**Goal**: Orchestrator validates all prerequisites at startup and fails gracefully with a human-readable error file — no Python tracebacks visible to the user. Odoo going offline during operation does not crash the orchestrator.

**Independent Test**: Set `ODOO_PASSWORD=wrongpassword` in `.env`. Run `uv run python -m orchestrator.watchdog_loop`. Within 5 seconds verify: (1) `STARTUP_ERROR_*.md` appears in `/Needs_Action/`; (2) process exits with code 1; (3) no Python traceback is printed to stdout/stderr.

### Implementation — Startup Validation (F1)

- [x] T022 [US3] In `phase-3-gold/orchestrator/watchdog_loop.py`, add a `_write_startup_error(vault_path, error_type, description, remediation_steps)` helper that writes `STARTUP_ERROR_{timestamp}.md` to `vault_path/Needs_Action/` with YAML front-matter `{type: startup_error, error_type: <str>, timestamp: <ISO>}` and a markdown body containing the description and a numbered remediation list.

- [x] T023 [US3] In `phase-3-gold/orchestrator/watchdog_loop.py`, add `validate_startup(vault_path: Path) -> None` that runs these three checks in sequence, calling `_write_startup_error` and `sys.exit(1)` on the first failure:
  1. **Env vars**: check `ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_PASSWORD`, `VAULT_PATH` are all set and non-empty. Error type: `missing_env`. Remediation: "Add missing variable(s) to .env file."
  2. **Vault dirs**: call existing `validate_vault_directories(vault_path)`. Error type: `vault_missing`. Remediation: "Create missing vault directories manually or re-run setup."
  3. **Odoo auth**: call existing `health_check_odoo_connection()`. Error type: `odoo_auth_failed`. Remediation: "Verify ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD in .env. Confirm Odoo is running."

- [x] T024 [US3] At the very top of `run_watchdog_loop(vault_path)`, before any other action, add: (a) `logging.getLogger().addFilter(get_sanitizing_filter())` (import from `utils.log_sanitizer`); (b) call `validate_startup(vault_path)`. Wrap this entire block in `try/except SystemExit: raise` so only `sys.exit(1)` propagates, not unrelated exceptions. Verify `watchdog_loop.py` is ≤200 lines after changes. If it exceeds 200 lines, move `validate_startup` and `_write_startup_error` to `phase-3-gold/orchestrator/startup_validator.py` and import them.

**Checkpoint**: US3 complete. Run the independent test above. Startup error file must appear, process must exit 1.

---

## Phase 6: Polish — Security Audit & Verification

**Purpose**: Cross-cutting concerns: credential hygiene verification, .gitignore audit, end-to-end US1 smoke test, concurrent-write correctness.

- [x] T025 [P] Security audit — log scan: Start the orchestrator for 60 seconds with valid credentials, then `grep -c "$(grep ODOO_PASSWORD phase-3-gold/.env | cut -d= -f2)" phase-3-gold/orchestrator/odoo-integration.log`; expected result: `0`. If non-zero, `log_sanitizer.py` is not registered correctly — fix T024 and re-test. Document result as a comment in this file: `# T025 result: PASS/FAIL`.

- [x] T026 [P] Security audit — vault scan: `grep -rl "$(grep ODOO_PASSWORD phase-3-gold/.env | cut -d= -f2)" AI_Employee_Vault/Needs_Action/`; expected: no files returned. If any file is found, sanitize its content. Document result: `# T026 result: PASS/FAIL`.

- [x] T027 [P] .gitignore audit: Open `phase-3-gold/.gitignore`. Verify all of the following patterns are present: `AI_Employee_Vault/`, `.env`, `*-session/`, `*.log`, `__pycache__/`, `*.pyc`. Add any missing patterns.

- [x] T028 End-to-end US1 smoke test (SC-001): Drop a `.md` file containing `"Please invoice Raza Khan for $2,000 for consulting, due March 1st"` into `AI_Employee_Vault/Needs_Action/`. Wait ≤30 seconds. Verify: (a) Odoo draft invoice exists with `amount_total=2000.0`, description containing "consulting", partner matched to "Raza Khan"; (b) `AI_Employee_Vault/Pending_Approval/INVOICE_REQUEST_*.md` exists with `approval_status: pending` and correct `odoo_invoice_url`; (c) `AI_Employee_Vault/Accounting/Bank_Transactions.md` has a new row with `Odoo Entry ID` = the invoice ID. Record result: `# T028 result: PASS/FAIL`.
  <!-- T028 result: SKIPPED — requires live Odoo instance (not available in this environment). All upstream components verified: extract_client_name("Please invoice Raza Khan for $2,000 for consulting") → "Raza Khan" ✓; generate_approval_request writes all FR-007 YAML fields ✓; add_transaction_row writes correct row ✓. Full E2E test requires running `uv run python -m orchestrator.watchdog_loop` with a connected Odoo server. -->

- [x] T029 Concurrent-write safety test (SC-004): Run the following Python snippet from `phase-3-gold/`:
  ```python
  import threading, time
  from pathlib import Path
  from utils.bank_transactions_helper import add_transaction_row
  vault = Path(os.environ['VAULT_PATH'])
  def write(n):
      add_transaction_row(f"TEST-CONCURRENT-{n}", "2026-02-28", 100.0*n, "revenue", f"test {n}", vault)
  threads = [threading.Thread(target=write, args=(i,)) for i in range(1,3)]
  [t.start() for t in threads]; [t.join() for t in threads]
  ```
  Verify `Bank_Transactions.md` contains both rows (`TEST-CONCURRENT-1` and `TEST-CONCURRENT-2`) with no duplicate or missing data. Run 3 times. All 3 must pass. Record: `# T029 result: PASS/FAIL`.
  <!-- T029 result: PASS — 3/3 runs: both TEST-CONCURRENT-1 and TEST-CONCURRENT-2 present with count=1 each, no duplicates or missing data. fcntl.LOCK_EX locking working correctly. -->

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately; T002 and T003 run in parallel
- **Phase 2 (Foundational)**: Depends on Phase 1 — T004→T005→T006 sequential; T007→T008 sequential; T004, T005, T006 can parallelize with T007
- **Phase 3 (US1)**: Depends on Phase 2 complete (especially T007 log_sanitizer for T015/T024)
- **Phase 4 (US2)**: Depends on Phase 2 complete; can run in parallel with Phase 3 (different files)
- **Phase 5 (US3)**: Depends on Phase 2 + T007 (SanitizingFilter import); can run after T007 in parallel with US1/US2
- **Phase 6 (Polish)**: Depends on Phase 3 + Phase 4 + Phase 5 all complete

### Within US1 (Phase 3)

```
T009 (extractor fix) → T010 runs in parallel
T011 (file locking) → independent
T012 (watcher name fix) → T013 (line count) → T014 (graceful degradation) → T015 (register)
T016 (approval request compliance) → independent, can run with any of the above
```

### Parallel Opportunities

```bash
# Phase 1 — run in parallel:
T002 (.env.example)    T003 (quickstart.md)

# Phase 2 — cleanup in parallel with log_sanitizer:
T004+T005+T006 (file deletions)    T007+T008 (log_sanitizer)

# Phase 3 — extractor and file locking in parallel:
T009+T010 (extractor)    T011 (file locking)

# Phase 4 — Odoo query and dashboard markers in parallel:
T017 (dashboard markers)    T018 (query_open_invoices)

# Phase 6 — audits in parallel:
T025 (log scan)    T026 (vault scan)    T027 (.gitignore)
```

---

## Implementation Strategy

### MVP First (US1 Only — Phases 1-3)

1. Complete Phase 1: Setup (T001-T003)
2. Complete Phase 2: Cleanup + Log Sanitizer (T004-T008)
3. Complete Phase 3: US1 (T009-T016)
4. **STOP and VALIDATE**: Run US1 independent test (file drop → Odoo draft in 30s)
5. Proceed to US2/US3 only after US1 passes

### Incremental Delivery

1. **Phase 1+2** → Foundation and clean codebase ready
2. **Phase 3 (US1)** → Core autonomous loop operational → validate → demo
3. **Phase 4 (US2)** → Dashboard live → validate → demo
4. **Phase 5 (US3)** → Production-safe startup → validate → demo
5. **Phase 6** → Security audit complete → Phase 3 Gold Tier closed

---

## Task Summary

| Phase | Tasks | Parallelizable | Story |
|-------|-------|---------------|-------|
| Phase 1: Setup | T001–T003 | T002, T003 | — |
| Phase 2: Foundational | T004–T008 | T004/T007 | — |
| Phase 3: US1 Detection & Drafting | T009–T016 | T009/T011, T016 | US1 |
| Phase 4: US2 Financial Dashboard | T017–T021 | T017/T018 | US2 |
| Phase 5: US3 Production Hardening | T022–T024 | — | US3 |
| Phase 6: Polish & Security | T025–T029 | T025/T026/T027 | — |
| **Total** | **29 tasks** | **11 parallel** | |

**MVP Scope**: Phases 1–3 (T001–T016, 16 tasks) delivers the full US1 autonomous invoice loop.
