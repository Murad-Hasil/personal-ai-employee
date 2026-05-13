# Feature Specification: Phase 3 — Gold Tier (Autonomous Employee)

**Feature Branch**: `003-phase-3-gold`  
**Created**: 2026-02-20  
**Status**: Draft  
**Input**: User description: "Create the technical specification for Phase 3: Gold Tier (Autonomous Employee). SCOPE: 1. Business Intelligence: Implement the 'Business Handover' logic. Claude must read 'Business_Goals.md' and 'Bank_Transactions.md' to track revenue vs. targets. 2. Proactive Reporting: Implement the 'Monday Morning CEO Briefing' generator (Page 14). It must summarize revenue, identify bottlenecks (tasks in /Done that took too long), and provide cost-optimization suggestions. 3. Accounting Integration: Define the integration with Odoo Community via the 'odoo-mcp' (JSON-RPC) for local accounting automation. 4. Advanced Autonomy: Formalize the 'Ralph Wiggum' loop (Page 12). Implement the 'File Movement' completion strategy where the loop exits only when a task file successfully moves to /Done. 5. System Reliability: Implement the 'Watchdog Process' (Page 18) in Python to monitor and auto-restart failed Sentinel scripts (Gmail/Filesystem Watchers). 6. Audit & Transparency: Implement structured JSON Audit Logging (Page 16) for every external action taken by the AI. CONSTRAINTS: All new logic, templates, and scripts must be stored in the '/phase-3-gold' folder. Follow the exact Markdown schemas for 'Business_Goals.md' and 'CEO_Briefing.md' provided in the blueprint. Ensure the Watchdog process uses the PID-check pattern defined in the documentation."

## Overview

Phase 3 (Gold Tier) transforms the personal AI employee from a reactive assistant into a proactive autonomous business partner. It introduces business intelligence capabilities, proactive reporting, accounting integration, enhanced loop autonomy, system reliability monitoring, and comprehensive audit logging.

This phase builds on Phase 2's HITL-gated email automation by adding strategic business awareness, financial tracking, and self-healing infrastructure.

## User Scenarios & Testing

### User Story 1 - Business Goals Tracking (Priority: P1) 🎯 MVP

The AI employee reads business goals from `Business_Goals.md` and tracks revenue progress against targets by analyzing `Bank_Transactions.md`. It provides real-time visibility into whether the business is on track to meet its quarterly and annual revenue targets.

**Why this priority**: Core business intelligence foundation. Without this, the AI cannot make informed decisions about task prioritization, resource allocation, or proactive recommendations. All downstream features (CEO briefing, cost optimization) depend on accurate business context.

**Independent Test**: Create `Business_Goals.md` with Q1 2026 revenue target of $50,000. Add `Bank_Transactions.md` with 5 transactions totaling $12,000 revenue. Run orchestrator. Verify Dashboard.md shows "Q1 2026 Revenue: $12,000 / $50,000 (24%)" and status indicator (on-track/at-risk/behind).

**Acceptance Scenarios**:

1. **Given** Business_Goals.md defines Q1 2026 revenue target of $50,000 and current date is Jan 15, **When** orchestrator runs and reads 3 revenue transactions totaling $8,000, **Then** Dashboard shows "Q1 2026: $8,000 / $50,000 (16%)" with "on-track" status (16% of quarter elapsed, 16% of target achieved)

2. **Given** Business_Goals.md defines annual target of $200,000 and current date is March 1, **When** orchestrator reads Bank_Transactions.md with $10,000 revenue (year-to-date), **Then** Dashboard shows "2026 Annual: $10,000 / $200,000 (5%)" with "behind" status (17% of year elapsed, only 5% of target achieved)

3. **Given** no Business_Goals.md file exists, **When** orchestrator runs, **Then** it logs WARN "Business goals file missing" and creates default Business_Goals.md template with placeholder targets

4. **Given** Business_Goals.md exists but Bank_Transactions.md is empty, **When** orchestrator runs, **Then** Dashboard shows "$0 / $50,000 (0%)" with "at-risk" status

---

### User Story 2 - Monday Morning CEO Briefing (Priority: P2)

Every Monday at 8 AM local time, the AI employee generates a structured CEO briefing summarizing the previous week's revenue, task completion velocity, bottlenecks (tasks that took longer than expected), and cost-optimization opportunities (e.g., excessive Claude API usage).

**Why this priority**: Proactive reporting is the hallmark of an autonomous employee. This delivers tangible business value by surfacing insights the user would otherwise miss. Depends on US1 (business tracking) but can be tested independently with mock data.

**Independent Test**: Set system clock to Monday 8:00 AM. Place 10 completed tasks in /Done (5 completed in <24h, 3 in 48h, 2 in 72h). Add Bank_Transactions.md with $5,000 revenue from previous week. Run orchestrator. Verify `/Briefings/BRIEFING_YYYY-MM-DD.md` is created with sections: Revenue Summary, Task Velocity, Bottlenecks (2 slow tasks listed), Cost Optimization (if API usage > threshold).

**Acceptance Scenarios**:

1. **Given** current day is Monday and time is 8:05 AM, **When** orchestrator runs for the first time today, **Then** it generates `/Briefings/BRIEFING_2026-02-17.md` with previous week's data (Feb 10-16) and logs INFO "CEO briefing generated"

2. **Given** previous week had 15 tasks completed (avg 36h each) and $8,000 revenue, **When** briefing is generated, **Then** it includes: "Revenue: $8,000 (160% of weekly target)", "Tasks: 15 completed, avg 36h per task", "Bottlenecks: 3 tasks exceeded 48h threshold"

3. **Given** Claude API usage last week was 2.5M tokens ($7.50 cost), **When** briefing is generated, **Then** Cost Optimization section recommends: "Consider caching repeated queries" and "Review planner prompt length (avg 1200 tokens per call)"

4. **Given** briefing was already generated today, **When** orchestrator runs again on same Monday, **Then** it skips briefing generation and logs INFO "Briefing already generated for this week"

---

### User Story 3 - Odoo Accounting Integration (Priority: P3)

The AI employee connects to a local Odoo Community instance via JSON-RPC to sync revenue transactions from `Bank_Transactions.md` into Odoo's accounting ledger. This eliminates manual double-entry and ensures the formal books stay synchronized with the AI's business intelligence data.

**Why this priority**: High business value for users with existing Odoo deployments, but not required for MVP. Can be fully implemented and tested independently with a local Odoo container. Provides path to future ERP integrations.

**Independent Test**: Start Odoo Community container on localhost:8069 with demo database. Configure odoo-mcp server in `.env` with credentials. Add 3 new revenue transactions to Bank_Transactions.md. Run orchestrator. Verify 3 new journal entries appear in Odoo's accounting ledger with matching amounts, dates, and descriptions. Verify `/Logs/odoo-sync.log` shows "3 transactions synced successfully".

**Acceptance Scenarios**:

1. **Given** Odoo is running and odoo-mcp configured in .env, **When** orchestrator detects 2 new transactions in Bank_Transactions.md (not yet synced), **Then** it calls odoo-mcp to create 2 journal entries in Odoo and marks transactions as "synced: true" in metadata

2. **Given** a transaction has "synced: true" metadata, **When** orchestrator runs, **Then** it skips this transaction and does not create duplicate Odoo entries

3. **Given** Odoo server is unreachable (connection refused), **When** orchestrator attempts sync, **Then** it logs ERROR "Odoo sync failed: connection refused", leaves transactions unsynced, and continues processing (does not crash)

4. **Given** Odoo returns authentication error (invalid credentials), **When** sync is attempted, **Then** orchestrator logs CRITICAL "Odoo authentication failed — check ODOO_USERNAME/ODOO_PASSWORD in .env", disables sync for this run, and continues

---

### User Story 4 - Enhanced Ralph Wiggum Loop (Priority: P1) 🎯 MVP

The orchestrator loop implements a "File Movement" completion strategy: it continues processing a single task through all steps (WATCH → READ → PLAN → DECIDE → GATE → ACT → WRITE) until that task file successfully moves to `/Done`. Only then does it exit or pick up the next task. This prevents partial processing and ensures task atomicity.

**Why this priority**: Critical correctness fix. Phase 2's loop could exit mid-task (e.g., after PLAN but before ACT), leaving tasks in inconsistent states. This hardens the loop for production reliability. Essential for autonomous operation.

**Independent Test**: Place `email-test.md` in /Needs_Action. Start orchestrator with file-movement mode enabled. Monitor logs. Verify loop does NOT exit until: (1) PLAN created, (2) Brain decision made, (3) HITL approval obtained (if sensitive), (4) Email sent successfully, (5) File moved to /Done. Confirm loop log shows "Task email-test.md completed — moved to Done" before exit.

**Acceptance Scenarios**:

1. **Given** task requires HITL approval (sensitive email), **When** orchestrator processes it, **Then** loop waits after GATE step, logs "Awaiting approval for email-test.md", and polls `/Logs/approval-signals.log` every 30s until APPROVED signal appears

2. **Given** email send fails (Gmail API error 500), **When** ACT step encounters error, **Then** orchestrator retries up to 3 times with exponential backoff (10s, 20s, 40s), logs each attempt, and only exits loop if all retries fail

3. **Given** task processing succeeds and file moves to /Done, **When** loop completes, **Then** it logs INFO "LOOP COMPLETE: email-test.md → Done" and Dashboard shows task in completed count

4. **Given** multiple tasks exist in /Needs_Action, **When** loop completes first task, **Then** it checks for pending approvals, then picks next highest-priority task (by received_at timestamp, oldest first) and repeats cycle

---

### User Story 5 - Watchdog Process for Sentinels (Priority: P2)

A dedicated Python watchdog process monitors the Gmail Watcher and Approval Watcher sentinels. It checks their PIDs every 60 seconds. If a sentinel crashes or becomes unresponsive, the watchdog automatically restarts it and logs the incident to `/Logs/watchdog.log`.

**Why this priority**: System reliability is essential for autonomous operation. Without this, a crashed Gmail watcher means missed emails until manual intervention. Enables true "set and forget" deployment. Depends on Phase 2 sentinels but is independently testable.

**Independent Test**: Start watchdog process. Manually kill the Gmail watcher process (`kill -9 <PID>`). Wait 60 seconds. Verify watchdog detects the dead process, logs "gmail_watcher crashed — restarting", spawns new gmail_watcher process, and updates watchdog.log with restart timestamp and new PID.

**Acceptance Scenarios**:

1. **Given** gmail_watcher process is running with PID 1234, **When** watchdog checks PIDs and finds process alive, **Then** it logs DEBUG "gmail_watcher (PID 1234) healthy" and continues monitoring

2. **Given** approval_watcher process crashes (PID no longer exists), **When** watchdog runs health check, **Then** it detects missing process, logs WARN "approval_watcher (PID 5678) not found — restarting", spawns new process, records new PID, and increments restart counter

3. **Given** a sentinel has restarted 5 times in 10 minutes (crash loop), **When** watchdog detects 6th restart attempt, **Then** it logs CRITICAL "approval_watcher in crash loop — disabling auto-restart" and sends alert (if alerting configured)

4. **Given** watchdog itself crashes, **When** user manually restarts it, **Then** it reads last known PIDs from `/Logs/watchdog-state.json`, validates processes are still running, and resumes monitoring

---

### User Story 6 - Structured Audit Logging (Priority: P3)

Every external action taken by the AI (email sent, Odoo transaction created, file moved to Done) is logged to `/Logs/audit.jsonl` in structured JSON format with: timestamp (ISO 8601), action type, actor ("claude-orchestrator"), target (email address, file path, etc.), outcome (success/failure), and any error details.

**Why this priority**: Critical for production environments requiring compliance, debugging, and user trust. Users can replay "what did the AI do and why" for any day. Lower priority for MVP but essential for enterprise adoption.

**Independent Test**: Enable audit logging in .env (`AUDIT_ENABLED=true`). Place email task in /Needs_Action. Approve and let orchestrator send email. Verify `/Logs/audit.jsonl` contains one JSON object per line with keys: `timestamp`, `action` ("send_email"), `actor` ("claude-orchestrator"), `target` ("recipient@example.com"), `outcome` ("success"), `metadata` (contains subject, message_id). Parse file with `jq` to validate JSON.

**Acceptance Scenarios**:

1. **Given** orchestrator sends an email successfully, **When** email is sent, **Then** audit log entry is appended: `{"timestamp":"2026-02-20T14:32:10Z","action":"send_email","actor":"claude-orchestrator","target":"client@example.com","outcome":"success","metadata":{"subject":"Re: Invoice","message_id":"abc123"}}`

2. **Given** Odoo sync creates 3 journal entries, **When** sync completes, **Then** 3 audit entries are written (one per transaction) with action "odoo_journal_entry" and metadata containing transaction amount and Odoo entry ID

3. **Given** a task file is moved to /Done, **When** file move occurs, **Then** audit log records: `{"action":"complete_task","target":"/Done/email-xyz.md","outcome":"success","metadata":{"original_path":"/Needs_Action/email-xyz.md","duration_hours":12}}`

4. **Given** Gmail API returns 403 Forbidden error, **When** email send fails, **Then** audit log records: `{"action":"send_email","target":"user@example.com","outcome":"failed","error":"Gmail API 403: Insufficient permissions"}`

---

### Edge Cases

- **What happens when Business_Goals.md is malformed (invalid YAML)?**  
  Orchestrator logs ERROR "Failed to parse Business_Goals.md", uses last known valid goals from cache, continues processing, and flags issue in Dashboard.

- **What happens when Bank_Transactions.md contains duplicate transaction IDs?**  
  Revenue tracking deduplicates by transaction ID; duplicates are logged as WARN and ignored in calculations.

- **What happens when Monday briefing generation fails (disk full, permission error)?**  
  Orchestrator logs ERROR "Briefing generation failed: [reason]", retries once after 5 minutes, and if still failing, skips briefing for this week and alerts user via Dashboard warning banner.

- **What happens when Odoo server is reachable but returns validation errors (invalid account code)?**  
  Sync logs ERROR with Odoo's validation message, marks transaction as "sync_failed" with error details in metadata, allows user to fix transaction data and retry.

- **What happens when Watchdog detects a sentinel is alive (PID exists) but not responding (zombie process)?**  
  Watchdog sends SIGTERM to process, waits 10 seconds, sends SIGKILL if still alive, then restarts. Logs "zombie process killed and restarted".

- **What happens when audit.jsonl exceeds 100MB?**  
  Log rotation creates audit.jsonl.1 (archive), starts fresh audit.jsonl. Keeps last 10 rotated logs (1GB total). Logs rotation event as first entry in new file.

- **What happens when a task has been waiting for approval for >48 hours?**  
  Orchestrator logs WARN "Stale approval: APPROVAL_xyz.md pending for 52 hours" in briefing's Bottlenecks section and optionally sends reminder notification.

## Requirements

### Functional Requirements

- **FR-001**: System MUST read `Business_Goals.md` on every orchestrator run to load current quarterly and annual revenue targets
- **FR-002**: System MUST parse `Bank_Transactions.md` to extract revenue transactions (amount, date, description, transaction_id) and compute year-to-date and quarter-to-date totals
- **FR-003**: System MUST calculate revenue progress percentage (actual vs. target) and assign status indicator: "on-track" (within 10% of pro-rata), "at-risk" (10-25% behind), "behind" (>25% behind)
- **FR-004**: Dashboard.md MUST display current quarter revenue progress, annual revenue progress, and status indicators updated on every orchestrator run
- **FR-005**: System MUST generate CEO briefing every Monday between 8:00-8:30 AM local time, covering previous Monday-Sunday week
- **FR-006**: CEO briefing MUST include sections: Revenue Summary (weekly revenue, comparison to weekly target), Task Velocity (tasks completed, avg time per task), Bottlenecks (tasks exceeding 48h duration), Cost Optimization (Claude API token usage, cost estimates, recommendations)
- **FR-007**: System MUST deduplicate briefing generation (max 1 briefing per week) using marker file or timestamp check
- **FR-008**: System MUST connect to Odoo Community via JSON-RPC using credentials from .env (ODOO_URL, ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD)
- **FR-009**: System MUST sync new transactions from Bank_Transactions.md to Odoo as journal entries (account_move) with proper account mapping
- **FR-010**: System MUST mark synced transactions with `synced: true` metadata to prevent duplicate Odoo entries
- **FR-011**: Orchestrator loop MUST implement file-movement completion strategy: continue processing single task through all 7 steps until file moves to /Done or fails after max retries
- **FR-012**: Orchestrator MUST poll `/Logs/approval-signals.log` every 30 seconds when waiting for HITL approval, with configurable timeout (default 24 hours)
- **FR-013**: Orchestrator MUST retry failed ACT steps (email send, Odoo sync) up to 3 times with exponential backoff (10s, 20s, 40s)
- **FR-014**: Watchdog process MUST monitor Gmail watcher and Approval watcher processes by checking PIDs every 60 seconds
- **FR-015**: Watchdog MUST restart crashed sentinel processes automatically and log restart events to `/Logs/watchdog.log` with timestamp and new PID
- **FR-016**: Watchdog MUST detect crash loops (>5 restarts in 10 minutes) and disable auto-restart for that sentinel, logging CRITICAL alert
- **FR-017**: Watchdog MUST persist sentinel PIDs to `/Logs/watchdog-state.json` for recovery after watchdog restart
- **FR-018**: System MUST log all external actions (email send, Odoo sync, task completion) to `/Logs/audit.jsonl` in JSON Lines format
- **FR-019**: Audit log entries MUST include: timestamp (ISO 8601 UTC), action type, actor, target, outcome (success/failed), optional error message, optional metadata dict
- **FR-020**: Audit log MUST rotate when exceeding 100MB, keeping last 10 archives (audit.jsonl.1 through audit.jsonl.10)
- **FR-021**: All new code MUST reside in `/phase-3-gold` directory following Phase 2's module structure (orchestrator/, sentinels/)
- **FR-022**: `Business_Goals.md` MUST follow schema: YAML front-matter with quarterly/annual targets, Markdown body with strategic objectives
- **FR-023**: `CEO_Briefing.md` MUST follow schema: YAML front-matter (week_start, week_end, generated_at), Markdown sections (Revenue Summary, Task Velocity, Bottlenecks, Cost Optimization, Strategic Recommendations)

### Key Entities

- **Business Goals**: Strategic revenue targets and objectives stored in `Business_Goals.md`. Attributes: quarterly_target (amount), annual_target (amount), current_quarter (e.g., "Q1 2026"), fiscal_year (e.g., 2026), strategic_objectives (list of text goals).

- **Revenue Transaction**: Financial income record in `Bank_Transactions.md`. Attributes: transaction_id (unique), date (ISO 8601), amount (decimal), description (text), category ("revenue" | "expense"), synced_to_odoo (boolean), odoo_entry_id (optional).

- **CEO Briefing**: Weekly executive summary in `/Briefings/BRIEFING_YYYY-MM-DD.md`. Attributes: week_start (date), week_end (date), generated_at (timestamp), revenue_summary (text + metrics), task_velocity (metrics), bottlenecks (list of tasks), cost_optimization (recommendations), strategic_notes (text).

- **Watchdog State**: Sentinel process monitoring state in `/Logs/watchdog-state.json`. Attributes: gmail_watcher_pid (int), approval_watcher_pid (int), last_check (timestamp), restart_counts (dict mapping process name to restart count), crash_loop_disabled (list of process names).

- **Audit Log Entry**: Structured action record in `/Logs/audit.jsonl`. Attributes: timestamp (ISO 8601 UTC), action (enum: send_email, odoo_journal_entry, complete_task, etc.), actor (string: "claude-orchestrator"), target (string: email/file path/resource ID), outcome (enum: success, failed), error (optional string), metadata (optional dict with action-specific details).

## Success Criteria

### Measurable Outcomes

- **SC-001**: CEO briefing is generated automatically every Monday morning within 30 minutes of 8:00 AM local time without manual intervention
- **SC-002**: Revenue tracking accuracy is 100% — Dashboard revenue totals match Bank_Transactions.md sums with zero discrepancy
- **SC-003**: Task completion rate improves by 30% — average time from task creation to Done decreases from 36 hours (Phase 2 baseline) to <25 hours with file-movement loop
- **SC-004**: Odoo sync achieves 99.9% reliability — fewer than 1 in 1000 transactions fail to sync (excluding Odoo downtime)
- **SC-005**: Watchdog restores crashed sentinels within 90 seconds of failure detection (60s check interval + 30s restart time)
- **SC-006**: System uptime reaches 99.5% — Sentinels run continuously for 7+ days without manual restarts (measured via watchdog logs)
- **SC-007**: Audit log provides complete action history — 100% of external actions are logged with valid JSON and parseable by standard tools (jq, python json module)
- **SC-008**: Zero data loss in revenue tracking — system recovers gracefully from malformed Business_Goals.md or Bank_Transactions.md without losing historical data
- **SC-009**: User reports "high confidence" in AI decision-making after reviewing 2 weeks of CEO briefings and audit logs
- **SC-010**: Cost optimization recommendations in briefings identify at least one actionable improvement per week (e.g., reduce prompt length, cache common queries)

## Assumptions

- **A-001**: User has already completed Phase 2 (Silver Tier) with working Gmail/Approval watchers and orchestrator loop
- **A-002**: User will manually create initial `Business_Goals.md` and `Bank_Transactions.md` files following provided templates
- **A-003**: User has a local Odoo Community instance running or will skip Odoo integration (odoo-mcp is optional)
- **A-004**: System clock is accurate and timezone is correctly configured for Monday briefing scheduling
- **A-005**: Disk space is sufficient for audit log growth (estimate: 1MB per 10,000 actions, ~10MB/week for active usage)
- **A-006**: User has Claude API access with sufficient token quota for increased usage (business intelligence queries add ~20% token overhead)
- **A-007**: Phase 3 does not modify Phase 2 code — all new logic is additive in `/phase-3-gold` directory
- **A-008**: Revenue transactions in Bank_Transactions.md use consistent currency (no multi-currency support in Phase 3)
- **A-009**: Watchdog process runs as a separate long-lived daemon (user will configure systemd/PM2 or run manually in tmux/screen)
- **A-010**: HITL approval timeout of 24 hours is acceptable default (configurable via .env if needed)

## Out of Scope

- **Multi-currency support**: Bank_Transactions.md assumes single currency (USD). Currency conversion deferred to Phase 4.
- **Advanced ERP integrations**: Only Odoo Community via odoo-mcp. SAP, QuickBooks, Xero integrations not included.
- **Predictive analytics**: CEO briefing reports historical data only. Revenue forecasting and ML-based predictions deferred to Phase 4.
- **Multi-user support**: System assumes single business owner. Role-based access control and team collaboration deferred.
- **Mobile/web dashboard**: Dashboard.md is Markdown file only. Web UI or mobile app out of scope.
- **Real-time alerts**: Watchdog logs to file only. Slack/email notifications for critical events (crash loops, briefing failures) deferred to Phase 4.
- **Custom accounting rules**: Odoo sync uses default account mapping. Complex tax rules, multi-entity consolidation out of scope.
- **Performance optimization**: No specific optimization for >10,000 transactions or >1,000 tasks. Indexing and query optimization deferred.
- **Backup and disaster recovery**: User responsible for vault backups. Automated backup strategies out of scope.
- **Internationalization**: All templates and prompts are English-only. Multi-language support deferred.

## Dependencies

### Phase 2 Prerequisites

Phase 3 requires the following Phase 2 components to be fully operational:

- **Vault structure**: All 9 canonical folders (Inbox, Needs_Action, Plans, Approved, Rejected, Done, Logs, Accounting, Briefings)
- **Gmail Watcher**: Sentinel polling Gmail and creating email-*.md tasks
- **Approval Watcher**: Sentinel monitoring Approved/Rejected folders and writing approval-signals.log
- **Orchestrator loop**: 7-step Ralph Wiggum loop (WATCH → READ → PLAN → DECIDE → GATE → ACT → WRITE)
- **HITL gate**: Approval request workflow for sensitive actions
- **Gmail tool**: Email sending via Gmail API with authentication
- **Dashboard**: Dashboard.md updates with pending/approved/done counts

### External Dependencies

- **Odoo Community** (optional): If accounting integration enabled, requires Odoo 15+ running locally or accessible via network, with XML-RPC enabled
- **odoo-mcp server** (optional): MCP server for Odoo JSON-RPC communication (to be configured in MCP settings)
- **Python 3.12+**: For watchdog process and enhanced orchestrator
- **System timezone configuration**: Correct local timezone for Monday briefing scheduling
- **Sufficient disk space**: Minimum 500MB free for logs and briefing history

### Internal Dependencies

Phase 3 user stories have these dependencies:

- **US1 (Business Tracking)** is foundational — US2 (CEO Briefing) depends on it
- **US4 (Enhanced Loop)** is foundational — US5 (Watchdog) monitors processes created by it
- **US2, US3, US6** can be implemented in parallel after US1 is complete
- **US5 (Watchdog)** should be implemented after US4 to monitor the enhanced loop
- **US6 (Audit Logging)** can be implemented independently and incrementally added to each action type

## Risks & Mitigations

### Risk 1: CEO Briefing Timing Reliability

**Risk**: Monday 8 AM briefing may not fire if orchestrator is not running at that time.

**Impact**: High — defeats purpose of proactive reporting  
**Likelihood**: Medium — depends on user's deployment pattern  
**Mitigation**: 
- Implement time-window check: briefing fires on *first orchestrator run after 8 AM Monday*
- Document cron/systemd timer pattern for users who want scheduled runs
- Add "missed briefing" detection: if Wednesday and no briefing for current week, generate retroactively and log WARNING

### Risk 2: Odoo Authentication Failures

**Risk**: Invalid credentials or expired sessions cause all Odoo syncs to fail.

**Impact**: Medium — accounting data becomes stale  
**Likelihood**: Medium — JSON-RPC sessions can expire  
**Mitigation**:
- Implement credential validation on startup (test connection before first sync)
- Cache last successful auth timestamp, re-authenticate if >24 hours old
- Provide clear error messages with .env troubleshooting steps
- Make Odoo integration optional (graceful degradation if disabled)

### Risk 3: Watchdog Crash Loop False Positives

**Risk**: Sentinel crashes due to transient error (network blip), watchdog restarts it, error repeats, triggers crash loop protection.

**Impact**: Low — auto-restart disabled, requires manual intervention  
**Likelihood**: Medium — network issues are common  
**Mitigation**:
- Increase crash loop threshold to 5 restarts in 10 minutes (lenient)
- Implement exponential backoff on restarts (1s, 2s, 4s, 8s, 16s delays)
- Log detailed error messages from crashed process to help diagnose root cause
- Add watchdog reset command to clear crash loop flag after user fixes issue

### Risk 4: Audit Log Growth

**Risk**: High activity (100+ actions/day) causes audit.jsonl to grow to GB scale, slowing disk I/O.

**Impact**: Low — disk space usage, minor performance hit  
**Likelihood**: Low — typical usage <50 actions/day  
**Mitigation**:
- Implement log rotation at 100MB threshold (configurable)
- Archive rotated logs with compression (gzip)
- Document log cleanup strategies (delete archives >90 days)
- Add audit log size to Dashboard metrics for visibility

### Risk 5: File Movement Loop Hangs

**Risk**: Task requires approval but user never moves file to Approved, loop waits indefinitely.

**Impact**: High — orchestrator stuck, no other tasks processed  
**Likelihood**: Medium — user may forget pending approvals  
**Mitigation**:
- Implement 24-hour approval timeout (configurable via .env)
- After timeout, move task to `/Rejected` with timeout note and continue loop
- Add "pending approval" count to Dashboard with warning if >3 tasks waiting >12 hours
- Log WARN every 6 hours while waiting: "Still awaiting approval for email-xyz.md (14 hours elapsed)"

## Next Steps

After spec approval:

1. **Clarification** (optional): Run `/sp.clarify` to identify any remaining ambiguities
2. **Planning**: Run `/sp.plan` to generate architecture and design decisions
3. **Task breakdown**: Run `/sp.tasks` to create granular implementation tasks
4. **Implementation**: Begin with US1 (Business Tracking) and US4 (Enhanced Loop) in parallel as P1 foundations
