# Tasks: Odoo Financial Integration (Gold Tier)

**Input**: Design documents from `/specs/004-odoo-financial-integration/`
**Prerequisites**: plan.md, spec.md, research.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Environment configuration and basic structure for Odoo integration

- [X] T001 Add ODOO_URL, ODOO_DB, ODOO_USER, and ODOO_PASSWORD to phase-1-bronze/.env file
- [X] T002 Verify .env file is listed in .gitignore to prevent credential exposure
- [X] T003 [P] Install required Python dependencies: python-dotenv (if not already installed)
- [X] T004 [P] Create phase-3-gold/orchestrator/odoo_client.py skeleton file with imports
- [X] T005 [P] Create phase-3-gold/utils/odoo_connection.py for connection pooling utilities
- [X] T006 [P] Create phase-3-gold/utils/odoo_error_handler.py for error mapping and notifications
- [X] T007 [P] Create phase-3-gold/utils/partner_matcher.py for client name fuzzy matching

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core Odoo client and utilities that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Odoo Client Implementation

- [X] T008 Implement OdooClient.__init__() in phase-3-gold/orchestrator/odoo_client.py with credential loading from environment variables
- [X] T009 Implement OdooClient.authenticate() method using xmlrpc.client to connect to /xmlrpc/2/common endpoint
- [X] T010 [P] Define custom exception classes in odoo_client.py: OdooAPIError, AuthenticationError, ConnectionError, NotFoundError, InvalidStateError, ValidationError
- [X] T011 [P] Implement OdooClient.execute() method with automatic credential passing to /xmlrpc/2/object endpoint
- [X] T012 Implement OdooClient.find_partner() method using name_search for fuzzy client name matching
- [X] T013 Implement OdooClient.create_invoice() method to create draft account.move records with move_type='out_invoice'
- [X] T014 Implement OdooClient.post_invoice() method to call action_post() and confirm invoices
- [X] T015 Implement OdooClient.cancel_invoice() method to call button_cancel() for rejected invoices
- [X] T016 Implement OdooClient.register_payment() method using account.payment.register wizard pattern
- [X] T017 Implement OdooClient.get_invoice_status() method to read invoice state and payment_state fields

### Connection and Error Handling Utilities

- [X] T018 Implement timeout transport class in phase-3-gold/utils/odoo_connection.py with 120-second timeout
- [X] T019 Implement retry logic with exponential backoff (3 attempts: 5s, 15s, 30s) in phase-3-gold/utils/odoo_connection.py
- [X] T020 Implement fault code mapping function in phase-3-gold/utils/odoo_error_handler.py (100→Auth, 200→NotFound, 400→BadRequest, 500→ServerError)
- [X] T021 Implement error notification generator in phase-3-gold/utils/odoo_error_handler.py to create files in AI_Employee_Vault/Needs_Action/

### Partner Matching Logic

- [X] T022 Implement find_partner_by_email() in phase-3-gold/utils/partner_matcher.py to search res.partner by email field
- [X] T023 Implement find_partner_by_phone() in phase-3-gold/utils/partner_matcher.py to search res.partner by phone/mobile fields
- [X] T024 Implement fuzzy_match_partner() in phase-3-gold/utils/partner_matcher.py using ilike operator for client name variations

### Logging Infrastructure

- [X] T025 Create AI_Employee_Vault/Logs/odoo-integration.log file with initial header
- [X] T026 Implement JSON line logger in phase-3-gold/utils/odoo_error_handler.py for structured audit logging (timestamp, operation, model, record_id, success/failure)

**Checkpoint**: Odoo client ready - all CRUD operations functional and tested

---

## Phase 3: User Story 1 - Invoice Request Detection and Draft Creation (Priority: P1) 🎯 MVP

**Goal**: Automatically detect invoice requests from WhatsApp/Gmail, extract details, create draft invoices in Odoo, and generate approval requests

**Independent Test**: Send a test WhatsApp/Gmail message with invoice details (e.g., "Please invoice me for $500 for consulting services, due March 1st") and verify: (1) draft invoice appears in Odoo, (2) approval request file in /Pending_Approval/, (3) Bank_Transactions.md updated with pending entry

### Invoice Request Detection

- [ ] T027 [P] [US1] Create phase-3-gold/orchestrator/invoice_request_watcher.py with watchdog-based WhatsApp/Gmail message monitoring
- [ ] T028 [P] [US1] Implement on_message_detected() handler in invoice_request_watcher.py to trigger invoice request workflow
- [ ] T029 [US1] Add invoice keyword detection logic (keywords: "invoice", "bill", "send invoice") to filter relevant messages in invoice_request_watcher.py

### Invoice Detail Extraction Skill

- [ ] T030 [P] [US1] Create phase-3-gold/skills/extract_invoice_details.py skill file
- [ ] T031 [US1] Implement regex pattern extraction in extract_invoice_details.py for: amount with currency symbols ($, USD), dates (Feb 28, 2026-02-28), client names, service descriptions
- [ ] T032 [US1] Implement validation logic in extract_invoice_details.py to set extraction_confidence='high' if all required fields extracted, else 'low'
- [ ] T033 [US1] Return structured dict from extract_invoice_details.py: {client_name, amount, description, due_date, extraction_confidence, needs_review[]}

### Draft Invoice Creation Skill

- [ ] T034 [P] [US1] Create phase-3-gold/skills/create_draft_invoice.py skill file
- [ ] T035 [US1] Implement partner lookup logic in create_draft_invoice.py using partner_matcher utilities (email/phone/name matching)
- [ ] T036 [US1] Implement invoice data preparation in create_draft_invoice.py: partner_id, move_type='out_invoice', invoice_date=today, invoice_date_due, invoice_line_ids with single line item
- [ ] T037 [US1] Call OdooClient.create_invoice() in create_draft_invoice.py and capture odoo_invoice_id
- [ ] T038 [US1] Generate odoo_invoice_url in create_draft_invoice.py: http://{ODOO_URL}/web#id={id}&model=account.move&view_type=form
- [ ] T039 [US1] Return structured dict from create_draft_invoice.py: {odoo_invoice_id, odoo_invoice_url, invoice_number, amount_total, state='draft'}

### Approval Request Generation Skill

- [ ] T040 [P] [US1] Create phase-3-gold/skills/generate_approval_request.py skill file
- [ ] T041 [US1] Implement YAML front-matter generation in generate_approval_request.py with schema: type, odoo_invoice_id, odoo_invoice_url, client_name, amount, currency, description, due_date, source_channel, source_message_id, request_date, approval_status='pending', confirmed_at=null, odoo_invoice_status='draft', error_log=null, needs_review[]
- [ ] T042 [US1] Implement markdown body generation in generate_approval_request.py with human-readable summary and review instructions
- [ ] T043 [US1] Generate unique filename in generate_approval_request.py: INVOICE_REQUEST_{timestamp}_{client_name_slug}.md
- [ ] T044 [US1] Write approval request file to AI_Employee_Vault/Pending_Approval/ using MCP filesystem tools

### Bank Transactions Integration

- [ ] T045 [US1] Extend Bank_Transactions.md schema in AI_Employee_Vault/Bank_Transactions.md: add columns for status, odoo_invoice_id, odoo_payment_id, odoo_invoice_url, invoice_confirmed_at, payment_date, payment_status
- [ ] T046 [US1] Implement add_transaction_entry() helper in phase-3-gold/utils/bank_transactions_helper.py to append new rows to Bank_Transactions.md
- [ ] T047 [US1] Create transaction entry in Bank_Transactions.md after draft creation: date=today, client_name, amount, description, transaction_type='invoice', status='pending_approval', odoo_invoice_id

### Workflow Integration

- [ ] T048 [US1] Register invoice_request_watcher in phase-3-gold/orchestrator/watchdog_loop.py SENTINELS list
- [ ] T049 [US1] Implement end-to-end workflow orchestration in invoice_request_watcher.py: extract → create_draft → generate_approval → log_transaction
- [ ] T050 [US1] Add error handling in invoice_request_watcher.py: catch partner not found, invalid data, Odoo connection failures, log to odoo-integration.log
- [ ] T051 [US1] Add [NEEDS REVIEW] flag logic in generate_approval_request.py when extraction_confidence='low' or partner not found

**Checkpoint**: User Story 1 complete - invoice requests create drafts, approval files, and transaction entries

---

## Phase 4: User Story 2 - Invoice Confirmation and Transaction Logging (Priority: P2)

**Goal**: Monitor /Approved directory for moved approval files, confirm invoices in Odoo (Draft→Posted), update Bank_Transactions.md with confirmed status

**Independent Test**: Manually create draft invoice in Odoo, create approval file in /Pending_Approval/, move to /Approved/, verify: (1) invoice status→Posted in Odoo, (2) Bank_Transactions.md status→invoiced, (3) file moved to /Done/ with metadata

**HITL Safety**: This phase implements the human approval gate - invoice confirmation only executes after explicit user approval (file movement to /Approved/)

### 1. Approval Listener - File System Watcher

**Purpose**: Monitor /Approved directory specifically for INVOICE_APPROVAL_*.md files

- [X] T052 [P] [US2] Create phase-3-gold/watchers/approval_listener.py file with watchdog FileSystemEventHandler base class
- [X] T053 [P] [US2] Implement __init__() in approval_listener.py: configure watched directory as AI_Employee_Vault/Approved/, set file pattern filter for INVOICE_APPROVAL_*.md
- [X] T054 [US2] Implement on_created() handler in approval_listener.py to detect file creation events (triggered when file moved from /Pending_Approval/ to /Approved/)
- [X] T055 [US2] Add file pattern validation in on_created(): verify filename matches INVOICE_APPROVAL_* pattern using regex, ignore other file types
- [X] T056 [US2] Implement debouncing logic in approval_listener.py: wait 2 seconds after file creation before processing (prevents partial write detection)
- [X] T057 [US2] Add file readiness check in approval_listener.py: verify file is not being written (check file size stable for 1 second)

### 2. Metadata Extraction - YAML Front-Matter Parsing

**Purpose**: Extract Odoo Invoice ID and Task ID from approved file YAML front-matter

- [X] T058 [P] [US2] Create phase-3-gold/utils/yaml_parser.py utility module for YAML front-matter extraction
- [X] T059 [US2] Implement parse_approval_file() in yaml_parser.py: read file content, split front-matter from markdown body using '---' delimiters
- [X] T060 [US2] Implement extract_metadata() in yaml_parser.py: parse YAML block with pyyaml, return dict with all front-matter fields
- [X] T061 [US2] Add validation in extract_metadata(): verify required fields present (odoo_invoice_id, task_id, client_name, amount, odoo_invoice_url)
- [X] T062 [US2] Implement get_odoo_invoice_id() in yaml_parser.py: extract and validate odoo_invoice_id field (must be positive integer)
- [X] T063 [US2] Implement get_task_id() in yaml_parser.py: extract task_id field from YAML (links vault task to Odoo invoice)
- [X] T064 [US2] Add error handling in parse_approval_file(): catch YAML parsing errors, malformed front-matter, missing delimiters, return structured error dict

### 3. Action Execution - Odoo Invoice Confirmation

**Purpose**: Call OdooClient.post_invoice() to confirm invoice in Odoo (Draft→Posted)

- [X] T065 [P] [US2] Create phase-3-gold/skills/execute_invoice_confirmation.py skill file
- [X] T066 [US2] Implement pre_confirmation_health_check() in execute_invoice_confirmation.py: call OdooClient.get_invoice_status(odoo_invoice_id)
- [X] T067 [US2] Add invoice state validation in pre_confirmation_health_check(): verify invoice exists, state='draft' (not already posted/cancelled)
- [X] T068 [US2] Implement confirm_invoice_in_odoo() in execute_invoice_confirmation.py: call OdooClient.post_invoice(odoo_invoice_id)
- [X] T069 [US2] Add post-confirmation verification in confirm_invoice_in_odoo(): re-read invoice state, verify state='posted' and capture final invoice number (e.g., INV/2026/0002)
- [X] T070 [US2] Implement capture_invoice_number() in execute_invoice_confirmation.py: extract invoice 'name' field from Odoo response, format as "Invoice INV/2026/0002 confirmed"

### 4. Vault State Update - File Movement and Content Append

**Purpose**: Update vault state after successful posting (move file, append invoice number, create log entry)

- [X] T071 [P] [US2] Create phase-3-gold/utils/vault_state_manager.py utility for vault file operations
- [X] T072 [US2] Implement move_to_done() in vault_state_manager.py: move file from AI_Employee_Vault/Approved/ to AI_Employee_Vault/Done/ preserving filename
- [X] T073 [US2] Implement append_invoice_number() in vault_state_manager.py: read file content, append "\n\n## Confirmation\n\n**Odoo Invoice Number**: INV/2026/0002\n**Confirmed At**: {ISO_timestamp}" to markdown body
- [X] T074 [US2] Implement update_yaml_metadata() in vault_state_manager.py: update YAML front-matter fields (confirmed_at, odoo_invoice_status='posted', approval_status='confirmed')
- [X] T075 [US2] Implement write_updated_file() in vault_state_manager.py: reconstruct file with updated YAML + updated markdown body, write to /Done/ directory
- [X] T076 [US2] Add atomic file write logic in write_updated_file(): write to temporary file first, then rename (prevents corruption on crash)

### 5. Transaction Logging - Audit Trail

**Purpose**: Log the Draft→Posted transition in odoo-integration.log

- [X] T077 [P] [US2] Extend phase-3-gold/utils/odoo_error_handler.py with log_invoice_confirmation() function
- [X] T078 [US2] Implement log_invoice_confirmation() in odoo_error_handler.py: append JSON line to AI_Employee_Vault/Logs/odoo-integration.log
- [X] T079 [US2] Define log entry schema for confirmation: {timestamp, event='invoice_confirmed', odoo_invoice_id, invoice_number, client_name, amount, previous_state='draft', new_state='posted', vault_file_path, task_id}
- [X] T080 [US2] Add log rotation check in log_invoice_confirmation(): if log file > 100MB, rotate to odoo-integration.log.1 and start new file
- [X] T081 [US2] Implement structured error logging in log_invoice_confirmation(): include stack traces for exceptions, sanitize sensitive data (no passwords/API keys)

### 6. Bank Transactions Update - Status Transition

**Purpose**: Update Bank_Transactions.md entry status from 'pending_approval' to 'invoiced'

- [X] T082 [US2] Create phase-3-gold/utils/bank_transactions_updater.py utility for Bank_Transactions.md modifications
- [X] T083 [US2] Implement find_transaction_by_invoice_id() in bank_transactions_updater.py: parse Bank_Transactions.md markdown table, locate row with matching odoo_invoice_id
- [X] T084 [US2] Implement update_transaction_status() in bank_transactions_updater.py: change status column from 'pending_approval' to 'invoiced'
- [X] T085 [US2] Implement add_confirmation_timestamp() in bank_transactions_updater.py: add invoice_confirmed_at timestamp to transaction row
- [X] T086 [US2] Implement write_updated_transactions() in bank_transactions_updater.py: reconstruct Bank_Transactions.md with updated row, preserve YAML front-matter and table formatting
- [X] T087 [US2] Add file locking in write_updated_transactions(): acquire lock before write, release after, prevent concurrent modification conflicts

### 7. Error Handling - action_post Failures

**Purpose**: Handle Odoo action_post failures gracefully with clear error notifications

- [X] T088 [P] [US2] Create phase-3-gold/skills/handle_confirmation_errors.py skill file
- [X] T089 [US2] Implement handle_invoice_not_found() in handle_confirmation_errors.py: triggered when OdooClient.get_invoice_status() raises NotFoundError
- [X] T090 [US2] Create error notification in handle_invoice_not_found(): write AI_Employee_Vault/Needs_Action/ERROR_odoo_invoice_missing_{invoice_id}.md with explanation "Invoice #{invoice_id} was deleted in Odoo before confirmation"
- [X] T091 [US2] Implement move_to_needs_action() in handle_confirmation_errors.py: move approval file from /Approved/ back to /Needs_Action/ (not /Done/) to allow user to investigate
- [X] T092 [US2] Implement handle_invalid_state() in handle_confirmation_errors.py: triggered when invoice state != 'draft' (already posted or cancelled)
- [X] T093 [US2] Create error notification in handle_invalid_state(): write ERROR_odoo_post_failed_{invoice_id}.md explaining "Invoice is in state '{current_state}' - can only confirm drafts"
- [X] T094 [US2] Implement handle_odoo_connection_failure() in handle_confirmation_errors.py: triggered on ConnectionError or timeout during post_invoice()
- [X] T095 [US2] Create retry notification in handle_odoo_connection_failure(): write RETRY_odoo_offline_{invoice_id}.md explaining "Odoo connection failed - approval file remains in /Approved/ for automatic retry"
- [X] T096 [US2] Implement retry queue logic in handle_confirmation_errors.py: if ConnectionError, keep file in /Approved/, add to retry queue with exponential backoff (5s, 15s, 30s)
- [X] T097 [US2] Add max retry limit in retry queue: after 3 failed connection attempts, move file to /Needs_Action/ with ERROR_max_retries_exceeded.md

### 8. Workflow Integration - End-to-End Orchestration

**Purpose**: Wire approval listener → metadata extraction → action execution → vault update → logging

- [X] T098 [US2] Implement orchestrate_approval_workflow() in approval_listener.py: main workflow coordinator function
- [X] T099 [US2] Wire workflow steps in orchestrate_approval_workflow(): (1) parse YAML → (2) health check → (3) post_invoice → (4) move to /Done → (5) append invoice number → (6) update Bank_Transactions.md → (7) log confirmation
- [X] T100 [US2] Add error routing in orchestrate_approval_workflow(): on any exception, call appropriate error handler (handle_invoice_not_found, handle_invalid_state, handle_odoo_connection_failure)
- [X] T101 [US2] Implement transaction rollback logic in orchestrate_approval_workflow(): if vault update fails after post_invoice succeeds, log critical error (invoice posted but vault not updated)
- [X] T102 [US2] Add workflow success notification in orchestrate_approval_workflow(): log "Invoice confirmation workflow completed successfully for #{invoice_id}" to odoo-integration.log

### 9. Registration and Testing

**Purpose**: Register approval_listener in watchdog loop and verify end-to-end workflow

- [X] T103 [US2] Register approval_listener instance in phase-3-gold/orchestrator/watchdog_loop.py SENTINELS list
- [X] T104 [US2] Add startup validation in watchdog_loop.py: verify AI_Employee_Vault/Approved/ directory exists, create if missing
- [X] T105 [US2] Add startup health check in watchdog_loop.py: test OdooClient connection, verify can read invoice status (fail fast if Odoo offline)
- [X] T106 [US2] Implement graceful shutdown in approval_listener.py: stop() method to cleanly terminate watchdog observer, flush pending logs
- [X] T107 [US2] Add integration test script in tests/orchestrator/test_approval_workflow.py: create mock approval file → move to /Approved/ → verify all workflow steps execute
- [X] T108 [US2] Add error scenario tests in test_approval_workflow.py: (1) missing invoice, (2) invalid state, (3) Odoo offline, verify error files created in /Needs_Action/

### Acceptance Criteria for User Story 2

**Manual Test Procedure**:
1. Create draft invoice in Odoo (via UI or API), note invoice ID
2. Create approval file in /Pending_Approval/: INVOICE_APPROVAL_test_{timestamp}.md with YAML containing odoo_invoice_id
3. Move approval file to /Approved/ directory
4. **Verify within 5 seconds**:
   - ✅ Invoice status in Odoo changed from 'draft' to 'posted'
   - ✅ Approval file moved to /Done/ directory
   - ✅ File content appended with "Odoo Invoice Number: INV/2026/XXXX"
   - ✅ Bank_Transactions.md status updated to 'invoiced' with confirmation timestamp
   - ✅ odoo-integration.log contains confirmation entry with all metadata
   - ✅ No error files created in /Needs_Action/

**Error Test Procedure**:
1. Delete draft invoice in Odoo before moving approval file
2. Move approval file to /Approved/
3. **Verify within 5 seconds**:
   - ✅ Approval file moved to /Needs_Action/ (not /Done/)
   - ✅ ERROR_odoo_invoice_missing_{id}.md created in /Needs_Action/
   - ✅ odoo-integration.log contains error entry with details
   - ✅ Invoice NOT posted in Odoo (health check prevented bad state)

**Checkpoint**: User Story 2 complete - approval/rejection workflows functional, transactions logged accurately, HITL safety preserved

---

## Phase 5: User Story 3 - Payment Recording from Bank Transactions (Priority: P3)

**Goal**: Monitor Bank_Transactions.md for payment status updates, create payment records in Odoo, sync invoice payment states

**Independent Test**: Manually update Bank_Transactions.md entry to add payment_date and payment_status='Paid', verify: (1) payment record in Odoo, (2) invoice status→Paid, (3) Bank_Transactions.md updated with odoo_payment_id

### Payment Update Detection

- [X] T073 [P] [US3] Create phase-3-gold/orchestrator/payment_update_watcher.py with file monitoring for AI_Employee_Vault/Bank_Transactions.md
- [X] T074 [P] [US3] Implement on_file_modified() handler in payment_update_watcher.py to detect payment_status field changes
- [X] T075 [US3] Parse Bank_Transactions.md in payment_update_watcher.py to identify rows with payment_status='Paid' or 'Partial' and missing odoo_payment_id
- [X] T076 [US3] Extract payment details: odoo_invoice_id, amount, payment_date, payment_status

### Payment Recording Skill

- [X] T077 [P] [US3] Create phase-3-gold/skills/record_payment.py skill file
- [X] T078 [US3] Implement invoice validation in record_payment.py: verify invoice exists and state='posted'
- [X] T079 [US3] Implement amount validation in record_payment.py: check payment amount <= invoice amount_residual
- [X] T080 [US3] Call OdooClient.register_payment() in record_payment.py with payment_date, amount, journal_id (default bank journal)
- [X] T081 [US3] Capture payment_id from Odoo response and read invoice payment_state (paid/partial/in_payment)
- [X] T082 [US3] Update Bank_Transactions.md entry in record_payment.py: add odoo_payment_id, update payment_status based on invoice payment_state
- [X] T083 [US3] Return structured dict from record_payment.py: {payment_id, invoice_id, payment_state, amount_residual}

### Partial Payment Handling

- [X] T084 [US3] Implement partial payment detection in record_payment.py: payment amount < invoice total
- [X] T085 [US3] Set payment_status='partial' in Bank_Transactions.md when invoice payment_state='in_payment'
- [X] T086 [US3] Log partial payment details to odoo-integration.log: amount paid, remaining balance

### Error Handling for Invalid Payments

- [X] T087 [US3] Implement NotFoundError handling in record_payment.py when referenced invoice doesn't exist
- [X] T088 [US3] Implement ValidationError handling in record_payment.py when payment amount > remaining balance
- [X] T089 [US3] Create error notifications in /Needs_Action/ for missing invoices or invalid amounts
- [X] T090 [US3] Log payment errors to odoo-integration.log with full context

### Workflow Integration

- [X] T091 [US3] Register payment_update_watcher in phase-3-gold/orchestrator/watchdog_loop.py
- [X] T092 [US3] Implement end-to-end payment workflow in payment_update_watcher.py: validate → register_payment → update_transaction
- [X] T093 [US3] Add retry logic for transient Odoo connection failures during payment registration

**Checkpoint**: User Story 3 complete - payment updates sync to Odoo automatically

---

## Phase 6: Transaction Auditing Enhancements

**Purpose**: Comprehensive audit logging for all financial operations

- [X] T094 [P] Extend JSON audit logger in phase-3-gold/utils/odoo_error_handler.py to include: odoo_move_id (invoice ID), odoo_payment_id, api_response_time_ms, operation_type (create_invoice/confirm_invoice/register_payment)
- [X] T095 [P] Add performance timing instrumentation in odoo_client.py: measure and log API response times for all execute_kw calls
- [X] T096 Add audit log entry creation in create_draft_invoice.py after successful invoice creation
- [X] T097 Add audit log entry creation in confirm_invoice.py after successful invoice confirmation
- [X] T098 Add audit log entry creation in record_payment.py after successful payment registration
- [X] T099 Implement log rotation policy in odoo_error_handler.py: max 100MB per file, keep last 10 rotations

---

## Phase 7: Dashboard Financial Health Integration

**Purpose**: Real-time financial metrics displayed in Dashboard.md

- [ ] T100 [P] Create phase-3-gold/skills/fetch_financial_health.py skill file
- [ ] T101 Implement get_open_invoices() in fetch_financial_health.py: query Odoo for account.move records with state='posted' and payment_state in ['not_paid', 'in_payment']
- [ ] T102 Calculate total_unpaid_amount in fetch_financial_health.py by summing amount_residual for all open invoices
- [X] T103 Calculate invoice_count metrics in fetch_financial_health.py: total_invoices, paid_invoices, unpaid_invoices, overdue_invoices
- [X] T104 Add "Financial Health" section to AI_Employee_Vault/Dashboard.md template with placeholders for metrics
- [X] T105 Implement dashboard update logic in fetch_financial_health.py: parse Dashboard.md, replace Financial Health section with current metrics
- [X] T106 Schedule periodic financial health updates in watchdog_loop.py: run every 15 minutes or on-demand trigger
- [X] T107 Add error handling in fetch_financial_health.py for Odoo connection failures: show "Odoo Offline" status in dashboard
- [X] T108 Format currency values in dashboard update: USD with commas (e.g., $12,345.67)

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Production readiness, documentation, and validation

- [ ] T109 [P] Create .env.example file with template Odoo credentials and comments
- [ ] T110 [P] Document Odoo setup requirements in specs/004-odoo-financial-integration/quickstart.md: installation, database setup, user permissions
- [ ] T111 [P] Add inline code comments to complex logic in odoo_client.py, partner_matcher.py, and all skills
- [ ] T112 Implement startup validation in watchdog_loop.py: verify Odoo credentials, test connection, check required directories exist
- [ ] T113 Add credential validation in OdooClient.__init__(): ensure ODOO_URL is localhost or local IP (enforce local-first principle)
- [ ] T114 Implement graceful degradation in watchers: if Odoo offline, pause invoice processing and show notification
- [ ] T115 Add file locking mechanism in bank_transactions_helper.py to prevent concurrent write conflicts
- [ ] T116 Validate Bank_Transactions.md schema version in payment_update_watcher.py: warn if v1.0 format detected
- [ ] T117 [P] Run manual acceptance tests per spec acceptance scenarios: US1 (draft creation), US2 (approval/rejection), US3 (payment recording)
- [ ] T118 Document troubleshooting guides in specs/004-odoo-financial-integration/troubleshooting.md: authentication failures, connection timeouts, missing partners
- [ ] T119 Performance optimization: implement LRU cache in partner_matcher.py for partner search results (max 100 entries, 1-hour TTL)
- [ ] T120 Security audit: verify no credentials logged to odoo-integration.log, sanitize error messages in /Needs_Action/ notifications

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (Phase 1) - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (Phase 2)
- **User Story 2 (Phase 4)**: Depends on Foundational (Phase 2) - can run parallel to US1 if staffed
- **User Story 3 (Phase 5)**: Depends on Foundational (Phase 2) - can run parallel to US1/US2 if staffed
- **Transaction Auditing (Phase 6)**: Depends on US1/US2/US3 completion
- **Dashboard Integration (Phase 7)**: Depends on Foundational (Phase 2) - can run parallel to user stories
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: No dependencies on other stories - can start after Foundational
- **User Story 2 (P2)**: No dependencies on US1 - independently testable (can approve manually-created drafts)
- **User Story 3 (P3)**: No dependencies on US1/US2 - independently testable (can record payments for manually-created invoices)

### Within Each User Story

**User Story 1**:
- T027-T029 (Watcher) can run parallel
- T030-T033 (Extraction Skill) can run parallel to watcher
- T034-T039 (Draft Skill) depends on extraction skill design
- T040-T044 (Approval Skill) can run parallel to draft skill
- T045-T047 (Bank Transactions) can run parallel to skills
- T048-T051 (Workflow Integration) depends on all skills complete

**User Story 2**:
- T052-T054 (Approval Watcher) and T061-T062 (Rejection Watcher) can run parallel
- T055-T060 (Confirm Skill) can run parallel to watchers
- T063-T065 (Rejection Handling) can run parallel to confirm skill
- T066-T069 (Error Handling) can run parallel to confirm skill
- T070-T072 (Workflow Integration) depends on all skills complete

**User Story 3**:
- T073-T076 (Payment Watcher) can run parallel
- T077-T083 (Payment Skill) can run parallel to watcher
- T084-T086 (Partial Payments) extends payment skill
- T087-T090 (Error Handling) can run parallel to payment skill
- T091-T093 (Workflow Integration) depends on all skills complete

### Parallel Opportunities

**Setup Phase**:
```bash
# Launch together:
T003, T004, T005, T006, T007
```

**Foundational Phase**:
```bash
# Launch together:
T010 (exceptions), T018-T019 (connection utils), T020-T021 (error handler)
T022-T024 (partner matcher all functions)
```

**User Story 1**:
```bash
# Launch together:
T027 (watcher), T030 (extraction skill), T034 (draft skill), T040 (approval skill)
```

**User Story 2**:
```bash
# Launch together:
T052 (approval watcher), T055 (confirm skill), T061 (rejection watcher)
```

**User Story 3**:
```bash
# Launch together:
T073 (payment watcher), T077 (payment skill)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T007)
2. Complete Phase 2: Foundational (T008-T026) - CRITICAL
3. Complete Phase 3: User Story 1 (T027-T051)
4. **STOP and VALIDATE**: Test US1 independently (send test invoice request, verify draft, approval, transaction)
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready (T001-T026)
2. Add User Story 1 → Test independently → Deploy/Demo (MVP! T027-T051)
3. Add User Story 2 → Test independently → Deploy/Demo (T052-T072)
4. Add User Story 3 → Test independently → Deploy/Demo (T073-T093)
5. Add Auditing + Dashboard → Deploy/Demo (T094-T108)
6. Polish for production → Final release (T109-T120)

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (T001-T026)
2. Once Foundational done:
   - Developer A: User Story 1 (T027-T051)
   - Developer B: User Story 2 (T052-T072)
   - Developer C: User Story 3 (T073-T093)
   - Developer D: Dashboard (T100-T108)
3. Stories integrate and test independently
4. Team completes Polish together (T109-T120)

---

## Notes

- [P] tasks = different files, no dependencies within same phase
- [Story] label maps task to specific user story for traceability
- Each user story independently completable and testable
- Stop at any checkpoint to validate story independently
- All file paths explicitly specified for immediate implementation
- Environment variables enforced for credential security
- Local-first principle validated in startup checks
- HITL workflow preserved via /Pending_Approval → /Approved pattern
