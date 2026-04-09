# Feature Specification: Phase 3 Gold Tier — Final Completion

**Feature Branch**: `005-phase3-gold-completion`
**Created**: 2026-02-28
**Status**: Draft
**Input**: User description: "Create the technical specification for the final completion of Phase 3: Gold Tier (Autonomous Employee). SCOPE: 1. Perception (US1: Detection): invoice_request_watcher.py, extract_invoice_details.py. 2. Financial Logic (US1: Drafting): create_draft_invoice.py, generate_approval_request.py. 3. Financial Health (Phase 7): fetch_financial_health.py, Dashboard.md. 4. Polish & Security (Phase 8): startup validation, graceful degradation, file locking, security audit. 5. Cleanup: remove temporary testing files."

## Context

Phase 3 Gold Tier infrastructure is partially complete. All foundational modules are scaffolded and the US2 (invoice confirmation) and US3 (payment recording) flows are operational. This feature closes the remaining gaps:

- **US1 end-to-end flow** is scaffolded but broken: client name extraction fails, function names are mismatched between modules, and the watcher is not registered in the main loop.
- **Financial health dashboard** (`fetch_financial_health.py`) does not exist.
- **Production hardening** is missing: no startup validation, no graceful Odoo-offline handling, no file locking for concurrent writes.
- **Cleanup** is needed: stale test files, duplicate directory paths, and temporary status documents clutter the codebase.

---

## User Scenarios & Testing

### User Story 1 — Invoice Request Detection and Draft Creation (Priority: P1)

When a client's invoice request arrives in `/Needs_Action/` (from WhatsApp, Gmail, or any other perception source), the AI Employee automatically detects the request keyword, extracts the invoice details (client name, amount, description, due date), creates a draft invoice in Odoo, and places a human-readable approval request file in `/Pending_Approval/` with a direct link to the Odoo draft.

**Why this priority**: This is the core autonomous loop that delivers immediate business value. It eliminates manual invoice entry and creates the HITL safety gate required by the constitution. Without this, the AI Employee cannot act on client requests.

**Independent Test**: Drop a markdown file containing "Please invoice Ali Khan for $1,500 USD for web development services, due March 15th" into `/Needs_Action/`. Within 30 seconds, verify: (1) a draft invoice appears in Odoo with correct fields, (2) an approval request file appears in `/Pending_Approval/` with the Odoo invoice URL, (3) a pending entry is written to `Bank_Transactions.md`.

**Acceptance Scenarios**:

1. **Given** a file appears in `/Needs_Action/` containing "Please invoice Raza Khan for $2,000 for consulting, due March 1st", **When** the invoice request watcher processes it, **Then** a draft invoice is created in Odoo with amount=2000, description="consulting", due_date="2026-03-01", partner matched to "Raza Khan", and an approval request file is created in `/Pending_Approval/` with the Odoo invoice URL and all extracted fields.

2. **Given** a message arrives with a clear amount but no client name (e.g. "Invoice $500 for logo design"), **When** the watcher processes it, **Then** a draft invoice is created with amount=500, description populated, partner_id=null (blank in Odoo), and the approval request is flagged `[NEEDS REVIEW: missing client name]` so the user can manually assign the partner before approving.

3. **Given** a file in `/Needs_Action/` contains unrelated content (e.g. a meeting note with no invoice keywords), **When** the watcher scans it, **Then** no Odoo action is taken, the file is left in `/Needs_Action/`, and nothing is logged to `odoo-integration.log`.

4. **Given** Odoo is unreachable when the watcher attempts to create a draft, **When** the connection fails after 3 retry attempts, **Then** an error notification is created in `/Needs_Action/ODOO_OFFLINE_*.md`, the original request file is preserved, and the system continues monitoring without crashing.

---

### User Story 2 — Financial Health Dashboard (Priority: P2)

The user opens `Dashboard.md` in their Obsidian vault and sees a live financial summary: total unpaid invoices, list of overdue clients, and year-to-date revenue — all pulled from Odoo automatically. The dashboard updates whenever the financial health skill is triggered.

**Why this priority**: Gives the user a single-pane view of business health without opening Odoo. Completes Phase 7 of the specification and closes the reporting loop.

**Independent Test**: With at least one open (unpaid) invoice in Odoo, trigger `fetch_financial_health.py` manually. Verify `Dashboard.md` is updated with: total unpaid amount, count of open invoices, oldest overdue client name, and a `last_updated` timestamp.

**Acceptance Scenarios**:

1. **Given** Odoo has 3 open invoices totalling $4,500, **When** `fetch_financial_health.py` runs, **Then** `Dashboard.md` is updated with `total_unpaid: $4,500`, `open_invoices: 3`, and a `last_updated` timestamp within 5 seconds of execution.

2. **Given** Odoo is unreachable when the dashboard skill runs, **When** the connection fails, **Then** `Dashboard.md` is NOT overwritten (stale data preserved), an error note is appended to the dashboard, and an error file is created in `/Needs_Action/`.

3. **Given** there are no open invoices in Odoo, **When** `fetch_financial_health.py` runs, **Then** `Dashboard.md` shows `total_unpaid: $0` and `open_invoices: 0` without error.

---

### User Story 3 — Production-Ready Startup and Resilience (Priority: P3)

When the orchestrator starts (`watchdog_loop.py`), it validates that all required infrastructure is ready: Odoo credentials are present, Odoo is reachable, and vault directories exist. If any check fails, it logs a clear error and either waits for the dependency (Odoo) or exits with an actionable message. During operation, if Odoo goes offline, invoice processing pauses gracefully and resumes when Odoo returns.

**Why this priority**: Prevents silent failures in production. Without startup validation, the system appears to run but silently fails on every invoice. Graceful degradation ensures the social media and other non-Odoo workflows keep running even during Odoo downtime.

**Independent Test**: Start the orchestrator with a wrong `ODOO_PASSWORD` in `.env`. Verify it logs `[STARTUP ERROR] Odoo authentication failed` and creates `/Needs_Action/STARTUP_ERROR.md` with remediation instructions, rather than crashing with a Python traceback.

**Acceptance Scenarios**:

1. **Given** `.env` is missing `ODOO_URL`, **When** `watchdog_loop.py` starts, **Then** it logs a human-readable error identifying the missing variable, creates a notification in `/Needs_Action/`, and exits cleanly (no unhandled exception).

2. **Given** Odoo is temporarily offline during operation (not at startup), **When** a new invoice request arrives, **Then** the watcher catches the connection error, logs it, creates an offline notification, and continues monitoring — it does NOT crash or stop the entire orchestrator.

3. **Given** two invoice request files arrive simultaneously, **When** both are processed concurrently, **Then** `Bank_Transactions.md` receives two separate correct entries without data corruption (file locking ensures sequential writes).

---

### Edge Cases

- **What if an invoice request file contains multiple amounts?** The extractor picks the largest amount and flags the request with `[NEEDS REVIEW: multiple amounts detected]`.
- **What if the extracted due date is in the past?** The draft is created with the extracted date and flagged `[NEEDS REVIEW: past due date]`.
- **What if `Bank_Transactions.md` is locked by another process?** File locking waits up to 10 seconds, then raises a clear error and creates a `/Needs_Action/` notification rather than corrupting the file.
- **What if the Odoo partner exists but has multiple matches?** The best fuzzy match is used and the approval request is flagged `[NEEDS REVIEW: multiple partner matches found]`.
- **What if credentials are accidentally written to `odoo-integration.log`?** The security audit establishes a sanitizer function that scrubs passwords and tokens before any log write.

---

## Requirements

### Functional Requirements

**US1 — Invoice Detection & Drafting**

- **FR-001**: The invoice request watcher MUST monitor `/Needs_Action/` for new `.md` files and scan their content for invoice keywords ("invoice", "bill", "send invoice", "charge").
- **FR-002**: The extractor MUST correctly parse client names from natural-language patterns (e.g. "invoice [Name] for", "bill to [Name]", "client: [Name]") with at least 90% accuracy on well-formed requests.
- **FR-003**: The extractor MUST parse monetary amounts with currency symbols ($, USD, PKR) and amounts expressed as words ("five hundred dollars").
- **FR-004**: The extractor MUST parse due dates in formats: "March 15", "15 March", "2026-03-15", "March 15th", "in 30 days".
- **FR-005**: When extraction confidence is "low" (any required field missing), the approval request MUST be flagged `[NEEDS REVIEW: <reason>]` listing each missing or ambiguous field.
- **FR-006**: `create_draft_invoice.py` MUST use the Odoo partner matcher utilities (`partner_matcher.py`) and pass the matched `partner_id` (or `None` if unmatched) to `OdooClient.create_invoice()`.
- **FR-007**: `generate_approval_request.py` MUST write a `.md` file to `/Pending_Approval/` with YAML front-matter containing: `type`, `odoo_invoice_id`, `odoo_invoice_url`, `client_name`, `amount`, `currency`, `description`, `due_date`, `source_channel`, `request_date`, `approval_status: pending`, `needs_review` list.
- **FR-008**: After draft creation, `Bank_Transactions.md` MUST receive a new row with: `date`, `client_name`, `amount`, `description`, `transaction_type: invoice`, `status: pending_approval`, `odoo_invoice_id`.
- **FR-009**: The invoice request watcher MUST be registered in `watchdog_loop.py` so it starts automatically with the orchestrator.
- **FR-010**: All function names MUST be consistent across modules (e.g. `add_transaction_entry` vs `add_transaction_row` mismatch must be resolved).

**Phase 7 — Financial Health**

- **FR-011**: `fetch_financial_health.py` MUST query Odoo for all `account.move` records with `state='posted'` and `payment_state` in `['not_paid', 'in_payment']`.
- **FR-012**: `fetch_financial_health.py` MUST calculate and write to `Dashboard.md`: total unpaid amount, count of open invoices, list of oldest 5 overdue clients, and a `last_updated` timestamp.
- **FR-013**: If Odoo is unreachable, `Dashboard.md` MUST NOT be overwritten; existing data MUST be preserved.

**Phase 8 — Polish & Security**

- **FR-014**: `watchdog_loop.py` MUST validate at startup: presence of all required `.env` variables, Odoo connectivity (authentication call), and existence of all required vault directories.
- **FR-015**: If startup validation fails, the system MUST create a `/Needs_Action/STARTUP_ERROR_*.md` file with a human-readable remediation checklist and exit cleanly.
- **FR-016**: If Odoo goes offline during operation, invoice-related watchers MUST catch the exception, log it, and continue — the orchestrator MUST NOT crash.
- **FR-017**: `bank_transactions_helper.py` MUST implement file locking (using `fcntl.flock` on Linux) before writing to `Bank_Transactions.md`, with a 10-second timeout.
- **FR-018**: The security audit MUST verify no credential values (passwords, API tokens, session UIDs) appear in `odoo-integration.log` or any `/Needs_Action/` notification files.

**Cleanup**

- **FR-019**: All temporary test files (`test_manual.py`, `test_session.py`, `test_session_check.py`, `diagnose_selectors.py`) MUST be removed from `phase-3-gold/social/`.
- **FR-020**: The duplicate nested directory `phase-3-gold/social/phase-3-gold/` MUST be removed.
- **FR-021**: Status documents (`IMPLEMENTATION_SUMMARY.md`, `ODOO_INTEGRATION_COMPLETE.md`, `PHASE3_COMPLETION_SUMMARY.md`, `US2_IMPLEMENTATION_*.md`) MUST be removed from `phase-3-gold/` root.
- **FR-022**: All new and modified Python files MUST stay within the 200-line constitution limit; logic exceeding this MUST be split into focused sub-modules.

### Key Entities

- **Invoice Request**: A markdown file in `/Needs_Action/` containing natural-language text that includes invoice intent keywords, client name, amount, and optional due date.
- **Approval Request**: A structured markdown file in `/Pending_Approval/` with YAML front-matter linking a vault record to an Odoo draft invoice via `odoo_invoice_id` and `odoo_invoice_url`.
- **Financial Health Snapshot**: An aggregated summary written to `Dashboard.md` representing the current state of all open/unpaid Odoo invoices at a point in time.
- **Bank Transaction Entry**: A row in `Bank_Transactions.md` linking a business event (invoice draft, confirmation, payment) to an Odoo record ID for audit trail purposes.

---

## Success Criteria

### Measurable Outcomes

- **SC-001**: A well-formed invoice request message placed in `/Needs_Action/` results in a draft Odoo invoice and a `/Pending_Approval/` file within 30 seconds, with zero manual steps.
- **SC-002**: Client name extraction succeeds for at least 90% of messages following common business patterns ("invoice [Name] for $X").
- **SC-003**: Starting the orchestrator with missing or wrong Odoo credentials produces a human-readable error in `/Needs_Action/` within 5 seconds — no Python traceback visible to the user.
- **SC-004**: Simultaneous processing of two invoice requests produces two correct, non-corrupted entries in `Bank_Transactions.md` — verified by running the scenario 10 times with zero data corruption.
- **SC-005**: `Dashboard.md` reflects current Odoo financial state within 5 seconds of `fetch_financial_health.py` execution.
- **SC-006**: After cleanup, `phase-3-gold/` contains zero files matching `test_*.py`, `diagnose_*.py`, `*_COMPLETE.md`, `*_STATUS.md`, or `*_SUMMARY.md` at the root level.
- **SC-007**: A full grep of `odoo-integration.log` for the actual password value in `.env` returns zero matches (credential sanitization verified).

---

## Assumptions

- Odoo Community Edition v19+ is running locally with XML-RPC accessible. Setup is user responsibility.
- The `.env` file already contains `ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_PASSWORD` from the Phase 4 foundation work.
- Vault directory structure (`/Needs_Action/`, `/Pending_Approval/`, `/Approved/`, `/Done/`, `/Logs/`) already exists from Phase 2/3 setup.
- `OdooClient`, `partner_matcher`, `odoo_error_handler`, and `odoo_connection` utilities are already implemented and tested (Phase 2 foundation — 26 tasks complete).
- File locking uses `fcntl` (Linux/WSL) — Windows compatibility is out of scope per local-first constraint.
- `Bank_Transactions.md` uses the markdown table format established in earlier phases.
- `Dashboard.md` already exists in the vault; this feature updates (not creates) it.

---

## Dependencies

- **Phase 2 Foundation** (complete): `odoo_client.py`, `partner_matcher.py`, `odoo_error_handler.py`, `odoo_connection.py` — all implemented and available.
- **US2/US3 Watchers** (complete): `approval_listener.py`, `payment_update_watcher.py` — operational and registered.
- **`.env` credentials**: Must be present and valid before US1 end-to-end testing.
- **Existing vault structure**: All vault directories must exist (verified by startup validation).

---

## Out of Scope

- Odoo installation, module configuration, or user permission setup.
- Multi-currency invoice extraction (USD only for initial implementation).
- Multi-line invoice items (single line item per invoice).
- Windows-compatible file locking (Linux/WSL only per local-first constraint).
- WhatsApp or Gmail perception layer changes — this feature only processes files that already appear in `/Needs_Action/`.
- Creating new Odoo partners (clients must already exist in Odoo or be created manually before approval).
- UI/dashboard beyond updating `Dashboard.md` (no web interface, no Obsidian plugin changes).

---

## Security & Privacy Considerations

- All Odoo credentials remain in `.env` only — never logged, never written to vault files.
- Sanitizer function must scrub password, session UID, and API key patterns before any log write.
- Error messages in `/Needs_Action/` must describe the problem without exposing credential values.
- `Bank_Transactions.md` and approval request files are treated as sensitive business data and must not be committed to version control (confirm `.gitignore` coverage).
