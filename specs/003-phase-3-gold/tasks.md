---
description: "Implementation tasks for Phase 3 — Gold Tier (Autonomous Employee)"
---

# Tasks: Phase 3 — Gold Tier (Autonomous Employee)

**Input**: Design documents from `/specs/003-phase-3-gold/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md

**Tests**: Tests are NOT explicitly requested in the specification, so test tasks are omitted per template guidance.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize phase-3-gold project environment and extend vault structure

- [ ] T001 Create phase-3-gold directory structure with subdirectories: orchestrator/, orchestrator/prompts/, sentinels/
- [ ] T002 Initialize Python 3.12 project in phase-3-gold/ using `uv init` and pin Python version with `uv python pin 3.12`
- [ ] T003 [P] Add dependencies to phase-3-gold/pyproject.toml: anthropic>=0.83.0, python-frontmatter>=1.0.0, pandas>=2.0.0, psutil>=5.9.0, python-dotenv>=1.2.1
- [ ] T004 [P] Create phase-3-gold/.env.example with Phase 3 environment variables: ODOO_ENABLED, ODOO_URL, ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, WATCHDOG_CHECK_INTERVAL, APPROVAL_TIMEOUT_HOURS
- [ ] T005 [P] Create phase-3-gold/.gitignore with entries: .env, .venv/, __pycache__/, *.pyc, .pytest_cache/
- [ ] T006 [P] Create AI_Employee_Vault/Business_Goals.md template with YAML front-matter schema from data-model.md
- [ ] T007 [P] Create AI_Employee_Vault/Bank_Transactions.md template with YAML front-matter and Markdown table schema from data-model.md
- [ ] T008 [P] Create AI_Employee_Vault/Logs/claude-usage.jsonl as empty file with header comment explaining JSON Lines format
- [ ] T009 [P] Create AI_Employee_Vault/Logs/audit.jsonl as empty file with header comment explaining audit log schema
- [ ] T010 [P] Create AI_Employee_Vault/Logs/watchdog-state.json with initial empty state: {"gmail_watcher": {}, "approval_watcher": {}}
- [ ] T011 [P] Create phase-3-gold/orchestrator/__init__.py as empty module
- [ ] T012 [P] Create phase-3-gold/sentinels/__init__.py as empty module

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core utilities and infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T013 Create phase-3-gold/orchestrator/vault.py with Vault class that loads vault path from VAULT_PATH env var and provides helper methods for reading/writing Markdown files with YAML front-matter
- [ ] T014 Create phase-3-gold/orchestrator/audit_logger.py with AuditLogger class implementing JSON Lines logging with methods: log(), rotate_if_needed() (100MB threshold per research.md R9)
- [ ] T015 Add track_claude_usage() decorator to phase-3-gold/orchestrator/audit_logger.py that wraps Anthropic API calls and logs token usage to claude-usage.jsonl per research.md R5
- [ ] T016 Create phase-3-gold/orchestrator/utils.py with helper functions: parse_markdown_table(), format_currency(), calculate_pro_rata_status() per research.md R2

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Business Goals Tracking (Priority: P1) 🎯 MVP

**Goal**: AI employee reads business goals from Business_Goals.md and tracks revenue progress against targets by analyzing Bank_Transactions.md, providing real-time visibility into quarterly and annual revenue status.

**Independent Test**: Create Business_Goals.md with Q1 2026 revenue target of $50,000. Add Bank_Transactions.md with 5 transactions totaling $12,000 revenue. Run orchestrator. Verify Dashboard.md shows "Q1 2026 Revenue: $12,000 / $50,000 (24%)" and status indicator (on-track/at-risk/behind).

### Implementation for User Story 1

- [ ] T017 [P] [US1] Create phase-3-gold/orchestrator/business_intelligence.py with load_business_goals() function that reads Business_Goals.md YAML front-matter and returns dict with fiscal_year, current_quarter, quarterly_target, annual_target, currency
- [ ] T018 [P] [US1] Add load_transactions() function to phase-3-gold/orchestrator/business_intelligence.py that parses Bank_Transactions.md table and returns list of transaction dicts with deduplication by transaction_id
- [ ] T019 [US1] Add calculate_revenue_status() function to phase-3-gold/orchestrator/business_intelligence.py implementing pro-rata algorithm per research.md R2 with tolerance bands (on-track/at-risk/behind)
- [ ] T020 [US1] Add update_dashboard_revenue() function to phase-3-gold/orchestrator/business_intelligence.py that writes quarterly and annual revenue progress sections to Dashboard.md
- [ ] T021 [US1] Add error handling to phase-3-gold/orchestrator/business_intelligence.py for malformed YAML (log ERROR, use cached goals) and duplicate transaction IDs (log WARN, deduplicate)
- [ ] T022 [US1] Extend Phase 2 orchestrator (create phase-3-gold/run_orchestrator.py that imports Phase 2 orchestrator) to call update_dashboard_revenue() in WRITE step after every loop iteration

**Checkpoint**: At this point, User Story 1 should be fully functional - Business tracking displays live revenue status in Dashboard

---

## Phase 4: User Story 4 - Enhanced Ralph Wiggum Loop (Priority: P1) 🎯 MVP

**Goal**: Orchestrator implements file-movement completion strategy - continues processing single task through all 7 steps until file successfully moves to /Done, preventing partial processing and ensuring task atomicity.

**Independent Test**: Place email-test.md in /Needs_Action. Start orchestrator with file-movement mode enabled. Monitor logs. Verify loop does NOT exit until: (1) PLAN created, (2) Brain decision made, (3) HITL approval obtained (if sensitive), (4) Email sent successfully, (5) File moved to /Done. Confirm loop log shows "Task email-test.md completed — moved to Done" before exit.

### Implementation for User Story 4

- [ ] T023 [US4] Create phase-3-gold/orchestrator/enhanced_loop.py with TaskStateMachine class defining states: PENDING, PLANNING, PLANNED, DECIDING, AWAITING_APPROVAL, APPROVED, ACTING, RETRYING, COMPLETED, FAILED
- [ ] T024 [US4] Add transition() method to TaskStateMachine in phase-3-gold/orchestrator/enhanced_loop.py that logs state changes and updates internal state
- [ ] T025 [US4] Add handle_action_failure() method to TaskStateMachine in phase-3-gold/orchestrator/enhanced_loop.py implementing retry logic with exponential backoff (10s, 20s, 40s) and max 3 retries per research.md R7
- [ ] T026 [US4] Add wait_for_approval() function to phase-3-gold/orchestrator/enhanced_loop.py that polls approval-signals.log every 30 seconds with 24-hour timeout (configurable via APPROVAL_TIMEOUT_HOURS env var)
- [ ] T027 [US4] Create run_enhanced_loop() function in phase-3-gold/orchestrator/enhanced_loop.py that implements the file-movement loop: pick task from /Needs_Action, create TaskStateMachine, loop through states until COMPLETED/FAILED
- [ ] T028 [US4] Add approval timeout handling to phase-3-gold/orchestrator/enhanced_loop.py: if wait_for_approval() returns TIMEOUT, move task to /Rejected with timeout note and pick next task
- [ ] T029 [US4] Update phase-3-gold/run_orchestrator.py to replace Phase 2 loop with run_enhanced_loop() from enhanced_loop.py

**Checkpoint**: At this point, enhanced loop prevents partial task processing - tasks complete atomically or fail with retries

---

## Phase 5: User Story 2 - Monday Morning CEO Briefing (Priority: P2)

**Goal**: Every Monday at 8 AM local time, AI employee generates structured CEO briefing summarizing previous week's revenue, task completion velocity, bottlenecks (tasks >48h), and cost-optimization opportunities.

**Independent Test**: Set system clock to Monday 8:00 AM. Place 10 completed tasks in /Done (5 completed in <24h, 3 in 48h, 2 in 72h). Add Bank_Transactions.md with $5,000 revenue from previous week. Run orchestrator. Verify /Briefings/BRIEFING_YYYY-MM-DD.md is created with sections: Revenue Summary, Task Velocity, Bottlenecks (2 slow tasks listed), Cost Optimization.

### Implementation for User Story 2

- [ ] T030 [P] [US2] Create phase-3-gold/orchestrator/ceo_briefing.py with get_week_boundaries() function that returns (week_start: Monday, week_end: Sunday) for given date per research.md R3
- [ ] T031 [P] [US2] Add should_generate_briefing() function to phase-3-gold/orchestrator/ceo_briefing.py that checks: (1) today is Monday, (2) time >= 8 AM, (3) briefing file for this week doesn't exist
- [ ] T032 [P] [US2] Add analyze_revenue() function to phase-3-gold/orchestrator/ceo_briefing.py that filters Bank_Transactions.md for previous week's transactions and calculates weekly revenue vs pro-rata target
- [ ] T033 [P] [US2] Add analyze_task_velocity() function to phase-3-gold/orchestrator/ceo_briefing.py that reads /Done/*.meta.md files, filters by moved_to_done_at in previous week, calculates avg duration and identifies bottlenecks (>48h) per research.md R4
- [ ] T034 [P] [US2] Add analyze_weekly_costs() function to phase-3-gold/orchestrator/ceo_briefing.py that parses claude-usage.jsonl for previous week, sums tokens/costs, generates recommendations per research.md R5
- [ ] T035 [US2] Create phase-3-gold/orchestrator/prompts/briefing_generation.md with Claude system prompt instructing how to format CEO briefing Markdown with 5 sections per research.md R10
- [ ] T036 [US2] Add generate_briefing() function to phase-3-gold/orchestrator/ceo_briefing.py that: (1) calls analyze_revenue/task_velocity/weekly_costs, (2) prompts Claude with briefing_generation.md template, (3) writes /Briefings/BRIEFING_YYYY-MM-DD.md with YAML front-matter
- [ ] T037 [US2] Extend phase-3-gold/orchestrator/enhanced_loop.py to call should_generate_briefing() in WRITE step after dashboard update, and call generate_briefing() if true
- [ ] T038 [US2] Add logging to phase-3-gold/orchestrator/ceo_briefing.py: INFO "CEO briefing generated" on success, WARN "Briefing generation failed" with retry once after 5 minutes
- [ ] T039 [US2] Update Phase 2 task metadata schema to add duration_hours and bottleneck fields to .meta.md sidecars when tasks move to /Done (extend phase-2-silver/vault.py or create wrapper in phase-3-gold)

**Checkpoint**: At this point, Monday briefings auto-generate with revenue, velocity, bottlenecks, and cost insights

---

## Phase 6: User Story 5 - Watchdog Process for Sentinels (Priority: P2)

**Goal**: Dedicated Python watchdog process monitors Gmail Watcher and Approval Watcher sentinels, checking PIDs every 60 seconds. If sentinel crashes, watchdog automatically restarts it and logs incident to /Logs/watchdog.log.

**Independent Test**: Start watchdog process. Manually kill Gmail watcher process (kill -9 <PID>). Wait 60 seconds. Verify watchdog detects dead process, logs "gmail_watcher crashed — restarting", spawns new gmail_watcher process, and updates watchdog.log with restart timestamp and new PID.

### Implementation for User Story 5

- [ ] T040 [P] [US5] Create phase-3-gold/watchdog.py with SentinelMonitor class that tracks sentinel name, pid_file path, start_command, restart_count, last_restart timestamp
- [ ] T041 [P] [US5] Add is_alive() method to SentinelMonitor in phase-3-gold/watchdog.py that checks if PID file exists and /proc/{pid} exists per research.md R8
- [ ] T042 [P] [US5] Add restart() method to SentinelMonitor in phase-3-gold/watchdog.py that: (1) sends SIGTERM to old PID, (2) waits 5s, (3) sends SIGKILL if still alive, (4) spawns new process with subprocess.Popen(..., start_new_session=True), (5) updates restart_count and last_restart
- [ ] T043 [US5] Add is_crash_loop() function to phase-3-gold/watchdog.py that detects >5 restarts in 10 minutes and returns True (threshold per research.md R8)
- [ ] T044 [US5] Create run_watchdog_loop() function in phase-3-gold/watchdog.py that: (1) loads watchdog-state.json, (2) checks each sentinel with is_alive(), (3) restarts if dead, (4) checks crash loop and disables auto-restart if detected, (5) saves updated state, (6) sleeps 60 seconds
- [ ] T045 [US5] Add load_watchdog_state() and save_watchdog_state() functions to phase-3-gold/watchdog.py that read/write AI_Employee_Vault/Logs/watchdog-state.json with sentinel PIDs, restart counts, crash_loop_disabled flags
- [ ] T046 [US5] Add main() entry point to phase-3-gold/watchdog.py that initializes two SentinelMonitor instances (gmail_watcher, approval_watcher) with their PID file paths and start commands, then calls run_watchdog_loop()
- [ ] T047 [US5] Modify phase-2-silver/sentinels/gmail_watcher_sentinel.py to write PID to /tmp/gmail_watcher.pid (or vault/Logs/pids/gmail_watcher.pid) on startup and delete on shutdown
- [ ] T048 [US5] Modify phase-2-silver/sentinels/approval_watcher_sentinel.py to write PID to /tmp/approval_watcher.pid on startup and delete on shutdown
- [ ] T049 [US5] Add logging to phase-3-gold/watchdog.py: DEBUG "sentinel healthy", WARN "sentinel crashed — restarting", CRITICAL "crash loop detected — disabling auto-restart"

**Checkpoint**: At this point, watchdog auto-restarts crashed sentinels within 90 seconds and prevents crash loops

---

## Phase 7: User Story 3 - Odoo Accounting Integration (Priority: P3)

**Goal**: AI employee connects to local Odoo Community instance via JSON-RPC to sync revenue transactions from Bank_Transactions.md into Odoo's accounting ledger, eliminating manual double-entry.

**Independent Test**: Start Odoo Community container on localhost:8069 with demo database. Configure odoo-mcp server in .env with credentials. Add 3 new revenue transactions to Bank_Transactions.md. Run orchestrator. Verify 3 new journal entries appear in Odoo's accounting ledger with matching amounts, dates, descriptions. Verify /Logs/odoo-sync.log shows "3 transactions synced successfully".

### Implementation for User Story 3

- [ ] T050 [P] [US3] Create phase-3-gold/orchestrator/odoo_sync.py with is_odoo_enabled() function that checks ODOO_ENABLED env var (defaults to false)
- [ ] T051 [P] [US3] Add validate_odoo_connection() function to phase-3-gold/orchestrator/odoo_sync.py that tests connection to Odoo URL and validates credentials on startup (returns error message if fails)
- [ ] T052 [P] [US3] Define ODOO_CREATE_JOURNAL_ENTRY_TOOL constant in phase-3-gold/orchestrator/odoo_sync.py with MCP tool schema for odoo_create_journal_entry per research.md R6
- [ ] T053 [US3] Add sync_transaction_to_odoo() function to phase-3-gold/orchestrator/odoo_sync.py that: (1) checks ODOO_ENABLED, (2) calls Claude with odoo_create_journal_entry tool, (3) parses tool_use response for entry_id, (4) returns {"status": "success"|"failed", "odoo_entry_id": int|None, "error": str|None}
- [ ] T054 [US3] Add sync_all_unsynced_transactions() function to phase-3-gold/orchestrator/odoo_sync.py that: (1) loads Bank_Transactions.md, (2) filters for "Synced to Odoo" == false, (3) calls sync_transaction_to_odoo() for each, (4) updates table rows with sync results
- [ ] T055 [US3] Add update_transaction_sync_status() helper to phase-3-gold/orchestrator/odoo_sync.py that rewrites Bank_Transactions.md Markdown table with updated "Synced to Odoo", "Odoo Entry ID", "Sync Error" columns
- [ ] T056 [US3] Add error handling to phase-3-gold/orchestrator/odoo_sync.py: if connection fails (unreachable), log ERROR and skip sync gracefully; if auth fails, log CRITICAL with .env troubleshooting message
- [ ] T057 [US3] Extend phase-3-gold/orchestrator/enhanced_loop.py WRITE step to call sync_all_unsynced_transactions() if ODOO_ENABLED=true, after dashboard update and before briefing check
- [ ] T058 [US3] Add audit logging to phase-3-gold/orchestrator/odoo_sync.py: log each sync attempt with action="odoo_journal_entry", target=transaction_id, outcome=success/failed, metadata={odoo_entry_id, amount}

**Checkpoint**: At this point, Odoo sync automates accounting ledger updates for new revenue transactions (optional feature, gracefully skipped if disabled)

---

## Phase 8: User Story 6 - Structured Audit Logging (Priority: P3)

**Goal**: Every external action taken by AI (email sent, Odoo transaction created, file moved to Done) is logged to /Logs/audit.jsonl in structured JSON format with timestamp, action type, actor, target, outcome, and metadata.

**Independent Test**: Enable audit logging in .env (AUDIT_ENABLED=true). Place email task in /Needs_Action. Approve and let orchestrator send email. Verify /Logs/audit.jsonl contains one JSON object per line with keys: timestamp, action ("send_email"), actor ("claude-orchestrator"), target ("recipient@example.com"), outcome ("success"), metadata (contains subject, message_id). Parse file with jq to validate JSON.

### Implementation for User Story 6

- [ ] T059 [P] [US6] Verify phase-3-gold/orchestrator/audit_logger.py AuditLogger class exists (created in T014) with log() method taking action, target, outcome, error, metadata parameters
- [ ] T060 [P] [US6] Add rotate_if_needed() method to AuditLogger in phase-3-gold/orchestrator/audit_logger.py that checks if audit.jsonl >100MB, rotates to audit.jsonl.1, keeps last 10 archives per research.md R9
- [ ] T061 [P] [US6] Add audit logging integration to Phase 2 gmail_tool.py (or create wrapper in phase-3-gold): wrap send_email_reply() to log action="send_email", target=recipient, metadata={subject, message_id, task_file}
- [ ] T062 [P] [US6] Add audit logging to phase-3-gold/orchestrator/odoo_sync.py sync_transaction_to_odoo(): log action="odoo_journal_entry", target=transaction_id, outcome=success/failed (already done in T058, verify implementation)
- [ ] T063 [P] [US6] Add audit logging to Phase 2 vault.py (or create wrapper): when task moves to /Done, log action="complete_task", target=/Done/filename.md, metadata={original_path, duration_hours}
- [ ] T064 [P] [US6] Add audit logging to phase-3-gold/orchestrator/ceo_briefing.py generate_briefing(): log action="generate_briefing", target=briefing filename, metadata={week_start, week_end, sections_count}
- [ ] T065 [P] [US6] Add audit logging to phase-3-gold/watchdog.py restart() method: log action="watchdog_restart", target=sentinel_name, metadata={old_pid, new_pid, restart_count}
- [ ] T066 [US6] Add audit logging to phase-3-gold/orchestrator/audit_logger.py rotate_if_needed(): after rotation, log action="log_rotation", target="audit.jsonl", metadata={rotated_size_mb, new_file_created}
- [ ] T067 [US6] Create AUDIT_ENABLED env var check in phase-3-gold/orchestrator/audit_logger.py log() method - skip logging if AUDIT_ENABLED != true (default: true)
- [ ] T068 [US6] Add validation to phase-3-gold/orchestrator/audit_logger.py: ensure timestamp is monotonically increasing (each entry > previous), log WARN if out-of-order detected

**Checkpoint**: At this point, all external actions are logged to audit.jsonl with complete traceability for compliance and debugging

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Integration, validation, and production-readiness tasks affecting multiple user stories

- [ ] T069 [P] Create phase-3-gold/README.md documenting: installation (uv sync), configuration (.env setup), running orchestrator and watchdog, Odoo optional setup
- [ ] T070 [P] Update specs/003-phase-3-gold/quickstart.md with step-by-step guide: prerequisites check, vault file creation (Business_Goals.md, Bank_Transactions.md), first run validation, Monday briefing test
- [ ] T071 [P] Add business intelligence validation script to phase-3-gold/scripts/validate_vault.py that checks: Business_Goals.md schema, Bank_Transactions.md table format, no duplicate transaction IDs, YAML front-matter parseable
- [ ] T072 Create phase-3-gold/run_full_system.sh launcher script that: (1) starts watchdog in background, (2) starts gmail/approval watchers from Phase 2, (3) runs orchestrator, (4) provides graceful shutdown on SIGINT
- [ ] T073 Add logging configuration to phase-3-gold/ using Python logging module: DEBUG to phase-3-gold/logs/debug.log, INFO+ to console, ERROR+ to phase-3-gold/logs/error.log
- [ ] T074 Run security audit on phase-3-gold/ codebase: grep for hardcoded secrets (sk-ant-, password literals), verify .env is gitignored, check file permissions on audit.jsonl (chmod 600)
- [ ] T075 Validate all modules are ≤200 lines per constitution: wc -l phase-3-gold/orchestrator/*.py phase-3-gold/watchdog.py, split any oversized modules
- [ ] T076 Create phase-3-gold/.env.example with all Phase 3 variables documented: VAULT_PATH, ANTHROPIC_API_KEY (from Phase 2), ODOO_*, WATCHDOG_CHECK_INTERVAL, APPROVAL_TIMEOUT_HOURS, AUDIT_ENABLED
- [ ] T077 Test revenue calculation edge cases: target=0 (should show "on-track" with 0%), future date (should show "pending"), past end date (should show "overdue")
- [ ] T078 Test CEO briefing generation with empty data: no transactions (should show $0 revenue), no tasks in /Done (should show 0 tasks completed), no bottlenecks
- [ ] T079 Test enhanced loop timeout scenario: create approval-required task, do NOT approve, verify loop times out after 24h (or configured APPROVAL_TIMEOUT_HOURS), moves task to /Rejected
- [ ] T080 Test watchdog crash loop detection: manually kill sentinel 6 times in 10 minutes, verify watchdog disables auto-restart after 5th restart and logs CRITICAL
- [ ] T081 Test Odoo sync graceful degradation: set ODOO_ENABLED=false, verify sync is skipped without errors; set invalid credentials, verify logs CRITICAL and continues
- [ ] T082 Run quickstart.md end-to-end validation: follow all steps from scratch, verify all success criteria from spec.md SC-001 through SC-010
- [ ] T083 Create phase-3-gold/CHANGELOG.md documenting Phase 3 additions: business intelligence, CEO briefing, Odoo sync, enhanced loop, watchdog, audit logging

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (T001-T012) completion - BLOCKS all user stories
- **User Stories (Phase 3-8)**: All depend on Foundational (T013-T016) completion
  - US1 (Business Tracking) and US4 (Enhanced Loop) are P1 MVP - can proceed in parallel after Phase 2
  - US2 (CEO Briefing) depends on US1 for revenue data and enhanced loop
  - US5 (Watchdog) depends on US4 (enhanced loop creates processes to monitor) and Phase 2 sentinels
  - US3 (Odoo) and US6 (Audit Logging) are independent, can start after Phase 2
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (Business Tracking - P1 MVP)**: Can start after Phase 2 - No dependencies on other stories
- **US4 (Enhanced Loop - P1 MVP)**: Can start after Phase 2 - No dependencies on other stories
- **US2 (CEO Briefing - P2)**: Depends on US1 (business intelligence) for revenue data; uses enhanced loop metadata
- **US5 (Watchdog - P2)**: Depends on US4 (enhanced loop) for processes to monitor; requires Phase 2 sentinels modified with PID files (T047-T048)
- **US3 (Odoo - P3)**: Can start after Phase 2 - Independent, optional feature
- **US6 (Audit Logging - P3)**: Can start after Phase 2 - Cross-cutting, integrates with all stories as they complete

### Recommended Implementation Order

**MVP Path (minimum viable product)**:
1. Phase 1: Setup (T001-T012)
2. Phase 2: Foundational (T013-T016)
3. US1: Business Tracking (T017-T022) - Revenue visibility
4. US4: Enhanced Loop (T023-T029) - Task atomicity
5. Validate MVP works independently

**Full Phase 3 Path**:
1. Complete MVP (above)
2. US2: CEO Briefing (T030-T039) - Proactive reporting
3. US5: Watchdog (T040-T049) - System reliability
4. US3: Odoo (T050-T058) - Accounting integration (optional, can skip)
5. US6: Audit Logging (T059-T068) - Compliance and debugging
6. Phase 9: Polish (T069-T083) - Production readiness

### Within Each User Story

- Tasks marked [P] can run in parallel within the same story
- Follow dependency order where not marked [P]
- Complete all tasks in a story before testing that story independently

### Parallel Opportunities

**Setup Phase (Phase 1):**
- T003, T004, T005, T006, T007, T008, T009, T010, T011, T012 can all run in parallel after T001-T002

**User Story 1 (Business Tracking):**
- T017, T018 can run in parallel (different functions)
- T019 depends on T017-T018 (uses load_business_goals and load_transactions)
- T020, T021 can run in parallel (different functions)

**User Story 4 (Enhanced Loop):**
- T023, T024, T025 are sequential (build TaskStateMachine class)
- T026 can run in parallel with T023-T025 (different function)

**User Story 2 (CEO Briefing):**
- T030, T031, T032, T033, T034 can all run in parallel (independent functions)
- T035 can run in parallel with T030-T034 (prompt template)

**User Story 5 (Watchdog):**
- T040, T041, T042 can run in parallel (build SentinelMonitor class methods)
- T047, T048 can run in parallel (modify different sentinel files)

**User Story 3 (Odoo):**
- T050, T051, T052 can all run in parallel (different functions/constants)

**User Story 6 (Audit Logging):**
- T061, T062, T063, T064, T065 can all run in parallel (integrations in different files)

**Polish Phase (Phase 9):**
- T069, T070, T071 can run in parallel (documentation and validation)
- T077-T081 can run in parallel (independent test scenarios)

---

## Parallel Example: User Story 1 (Business Tracking)

```bash
# Launch all parallelizable tasks for User Story 1 together:
Task T017: "Create load_business_goals() in business_intelligence.py"
Task T018: "Create load_transactions() in business_intelligence.py"

# Then sequentially:
Task T019: "Create calculate_revenue_status() (depends on T017-T018)"
Task T020: "Create update_dashboard_revenue()"
Task T021: "Add error handling"
Task T022: "Integrate with orchestrator WRITE step"
```

---

## Implementation Strategy

### MVP First (US1 + US4 Only)

1. Complete Phase 1: Setup (T001-T012)
2. Complete Phase 2: Foundational (T013-T016) - CRITICAL - blocks all stories
3. Complete Phase 3: User Story 1 - Business Tracking (T017-T022)
4. Complete Phase 4: User Story 4 - Enhanced Loop (T023-T029)
5. **STOP and VALIDATE**: Test business tracking displays in Dashboard, test loop completes tasks atomically
6. Deploy/demo if ready - this is the MVP

### Incremental Delivery

1. Complete Setup + Foundational (T001-T016) → Foundation ready
2. Add US1 (Business Tracking) → Test independently → Validate revenue tracking works
3. Add US4 (Enhanced Loop) → Test independently → Validate tasks complete atomically
4. Add US2 (CEO Briefing) → Test independently → Validate Monday briefings generate
5. Add US5 (Watchdog) → Test independently → Validate crashed sentinels restart
6. Add US3 (Odoo) if needed → Test independently → Validate transactions sync to Odoo
7. Add US6 (Audit Logging) → Test independently → Validate all actions logged
8. Polish (Phase 9) → Integration testing and production prep
9. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (T001-T016)
2. Once Foundational is done:
   - Developer A: US1 (Business Tracking) + US2 (CEO Briefing) - related, sequential
   - Developer B: US4 (Enhanced Loop) + US5 (Watchdog) - related, sequential
   - Developer C: US3 (Odoo) + US6 (Audit Logging) - independent features
3. Stories complete and integrate independently
4. Team validates together in Phase 9

---

## Notes

- [P] tasks = different files or independent functions, no dependencies
- [Story] label maps task to specific user story for traceability (US1, US2, US3, US4, US5, US6)
- Each user story should be independently completable and testable
- Tests are omitted per specification (no TDD requested)
- Stop at any checkpoint to validate story independently
- Commit after each task or logical group
- All code must reside in /phase-3-gold folder (Phase 2 code remains untouched except T047-T048 for PID file writes)
- Validate constitution compliance: ≤200 lines per file, secrets in .env only, HITL gate preserved
- Odoo integration (US3) is optional - can be skipped if no Odoo instance available
- MVP = US1 (Business Tracking) + US4 (Enhanced Loop) provides core autonomous employee capabilities
- Full Phase 3 = All 6 user stories + polish = production-ready autonomous business partner
