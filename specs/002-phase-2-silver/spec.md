# Feature Specification: Phase 2 — Silver Tier (Functional Assistant)

**Feature Branch**: `002-phase-2-silver`
**Created**: 2026-02-19
**Status**: Draft
**Input**: User description: "Create the technical specification for Phase 2: Silver Tier (Functional Assistant)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Gmail Watcher Surfaces Important Emails as Tasks (Priority: P1)

As the business owner, I want unread emails marked "Important" in my Gmail inbox to
automatically appear as action files in `/Needs_Action/` so that the AI Employee is
aware of incoming communication without me manually forwarding or copying anything.

**Why this priority**: The Gmail Watcher is the new "Sense" that unlocks all downstream
reasoning and action in Phase 2. Without it, the system can only perceive locally dropped
files (Phase 1). Every other story in this phase depends on tasks flowing in from Gmail.

**Independent Test**: Mark a real email as "Important" in Gmail. Within 60 seconds, confirm
a corresponding `email-[sender]-[subject-slug].md` file appears in `/Needs_Action/` with
correct metadata (sender, subject, received timestamp, snippet). The email is not deleted
or modified in Gmail.

**Acceptance Scenarios**:

1. **Given** the Gmail Watcher is running, **When** a new unread email arrives in the
   "Important" label, **Then** a Markdown action file is created in `/Needs_Action/` within
   60 seconds of the email's arrival in Gmail.
2. **Given** an email action file is created in `/Needs_Action/`, **When** the file is
   inspected, **Then** it contains: sender email address, subject line, received timestamp
   (ISO 8601), a plain-text body snippet (first 500 characters), and `status: Pending`.
3. **Given** the Gmail Watcher has already processed an email, **When** the watcher polls
   again, **Then** the same email is NOT duplicated — each email is processed exactly once.
4. **Given** Gmail API credentials are invalid or expired, **When** the watcher attempts to
   poll, **Then** an error entry is appended to `/Logs/gmail-watcher.log` and the watcher
   continues polling on schedule without crashing.
5. **Given** the Gmail Watcher starts up, **When** it initializes, **Then** it reads the
   OAuth token from the environment (not hardcoded) and logs a successful connection to
   `/Logs/gmail-watcher.log`.
6. **Given** multiple Important emails arrive simultaneously, **When** the watcher polls,
   **Then** all unread Important emails are processed and each produces a separate action
   file without any being dropped or duplicated.

---

### User Story 2 — Planning Loop Generates PLAN Files for Every Task (Priority: P2)

As the business owner, I want the AI Employee to automatically generate a structured plan
file in `/Plans/` for every task that arrives in `/Needs_Action/` so that I can see
Claude's proposed approach and any required approvals before any action is taken.

**Why this priority**: The Planning Loop introduces Claude's reasoning as a visible,
auditable artifact. Without plans, the business owner cannot review what the AI intends
to do before it acts — making the HITL workflow (US3) impossible to implement safely.

**Independent Test**: Place any task file in `/Needs_Action/`. Run the planning loop once.
Confirm a `PLAN_[task-filename].md` file exists in `/Plans/` containing: a plain-English
summary of the task, a numbered list of proposed steps, an explicit list of any sensitive
actions requiring approval, and a confidence level. The original task file remains in
`/Needs_Action/` unchanged.

**Acceptance Scenarios**:

1. **Given** a task file arrives in `/Needs_Action/`, **When** the planning loop runs,
   **Then** Claude generates a `PLAN_[task-filename].md` file in `/Plans/` before any
   action is taken on the task.
2. **Given** a plan file is created in `/Plans/`, **When** it is opened, **Then** it
   contains: a plain-English task summary, a numbered step list, an explicit sensitive-action
   flag (yes/no), and a confidence rating (high/medium/low).
3. **Given** Claude's plan identifies one or more sensitive actions, **When** the plan is
   written, **Then** the sensitive actions are listed clearly with a note that each requires
   human approval before execution.
4. **Given** the planning loop runs and `/Needs_Action/` is empty, **When** it checks for
   tasks, **Then** it exits cleanly and appends a "No tasks found" entry to `/Logs/loop.log`.
5. **Given** the Claude API fails during plan generation, **When** the error occurs, **Then**
   the task remains in `/Needs_Action/` unchanged, the error is logged to `/Logs/loop.log`,
   and no partial plan file is written.

---

### User Story 3 — HITL Approval Gate for Sensitive Actions (Priority: P3)

As the business owner, I want any sensitive action (such as sending an email) to be held
in `/Needs_Action/` as an approval request that I must explicitly move to `/Approved/`
before the AI Employee executes it, so that I remain in full control of all external
communications.

**Why this priority**: HITL is the constitutional safety gate. Without it, the system
would send emails autonomously — creating legal, reputational, and business risk. It must
be in place before the email-sending skill (US4) is activated.

**Independent Test**: A task arrives that requires sending an email reply. Confirm an
approval request file appears in `/Needs_Action/` with the proposed email draft. Move the
file to `/Approved/`. Confirm the AI Employee detects the move and marks the action as
approved-and-pending-execution (or rejects it if moved to `/Rejected/`). Moving to
`/Rejected/` must permanently halt execution of that specific action.

**Acceptance Scenarios**:

1. **Given** Claude's plan identifies an email send as a sensitive action, **When** the
   orchestrator reads the plan, **Then** it writes an approval request file to `/Needs_Action/`
   containing the proposed email draft (recipient, subject, body) and does NOT send anything.
2. **Given** an approval request file exists in `/Needs_Action/`, **When** the business
   owner moves it to `/Approved/`, **Then** the Approval Watcher detects the move within
   10 seconds and marks the action as cleared for execution.
3. **Given** an approval request is moved to `/Approved/`, **When** the action is executed,
   **Then** the email is sent via the MCP email tool and the approval file is moved to
   `/Done/` with a confirmation note appended.
4. **Given** an approval request file is moved to `/Rejected/`, **When** the Approval
   Watcher detects this, **Then** the action is permanently cancelled, the file is archived
   in `/Rejected/`, and a cancellation entry is appended to `/Logs/loop.log`.
5. **Given** an approval request file sits in `/Needs_Action/` unreviewed, **When** the
   orchestrator runs, **Then** it does NOT re-queue, re-send, or duplicate the request —
   it leaves it pending until the human acts.
6. **Given** the system restarts while approval requests are pending, **When** the watchers
   reinitialize, **Then** all pending approval requests in `/Needs_Action/` are preserved
   and rehydrated without loss.

---

### User Story 4 — Email Reply via MCP Email Tool (Priority: P4)

As the business owner, I want the AI Employee to send email replies on my behalf after
receiving explicit approval, so that I can respond to important emails quickly without
composing every message myself.

**Why this priority**: Email sending is the first "Hand" action — the first time the system
writes to the external world. It requires US1 (email input), US2 (planning), and US3
(HITL gate) to all be in place first, making it the correct final story.

**Independent Test**: An approved email reply action exists in `/Approved/`. Run the
execution loop. Confirm the email is sent, the approval file moves to `/Done/` with a
sent-confirmation note, and the original Gmail thread is not modified (no auto-archive,
no label changes in Gmail).

**Acceptance Scenarios**:

1. **Given** an approved email action exists in `/Approved/`, **When** the execution loop
   runs, **Then** the email is dispatched via the configured email MCP tool.
2. **Given** the email is sent successfully, **When** the MCP tool confirms delivery,
   **Then** a confirmation note is appended to the action file and it is moved to `/Done/`.
3. **Given** the MCP email tool returns an error (e.g., SMTP failure), **When** the send
   fails, **Then** the error is logged to `/Logs/loop.log`, the action file remains in
   `/Approved/` for retry, and `Dashboard.md` is updated to show the failed send.
4. **Given** an email action is executed, **When** `Dashboard.md` is read afterwards,
   **Then** it shows the sent email as a recent activity with recipient, subject, and
   sent timestamp.

---

### User Story 5 — Dashboard Shows Pending Approvals and Recent Activity (Priority: P5)

As the business owner, I want `Dashboard.md` to display pending approvals and recent AI
activity so that I have a single-glance status view without opening individual folders.

**Why this priority**: The Dashboard is the business owner's primary visibility tool.
As the system grows in Phase 2 to handle email and HITL, the Dashboard must reflect this
increased activity. It is not blocking — earlier stories work without it — making it the
lowest priority in this phase.

**Independent Test**: After any orchestrator loop run (planning, approval, or email send),
open `Dashboard.md` and confirm it lists: count of pending approval requests, count of
tasks in `/Needs_Action/`, the most recent activity (with timestamp and one-line summary),
and any failed actions. All values must reflect current vault state, not cached data.

**Acceptance Scenarios**:

1. **Given** one or more approval requests are in `/Needs_Action/`, **When** `Dashboard.md`
   is updated, **Then** it shows an accurate count of pending approvals and a list of their
   subjects or filenames.
2. **Given** an email is sent or an action completes, **When** the orchestrator writes the
   outcome, **Then** `Dashboard.md` is updated within one loop cycle to show the action
   as a recent activity entry with a timestamp.
3. **Given** a failed action exists in the logs, **When** `Dashboard.md` is updated, **Then**
   it surfaces the most recent failure with a one-line error summary.
4. **Given** `Dashboard.md` is being written by the orchestrator, **When** Obsidian has the
   file open, **Then** the write MUST be atomic (no partial content visible to the user)
   and MUST NOT crash the orchestrator on file-lock contention.

---

### Edge Cases

- What happens if a Gmail "Important" email has no body (e.g., an attachment-only email)?
  The watcher MUST create the action file with `body_snippet: (no text body)` and flag
  `has_attachment: true`.
- What happens if an approval request file is manually deleted from `/Needs_Action/` without
  being moved to `/Approved/` or `/Rejected/`? The system MUST log a warning to
  `/Logs/loop.log` and take no further action on that request.
- What happens if two approval request files for the same Gmail thread exist simultaneously?
  Each approval file MUST be independently reviewable and executable — no de-duplication
  of approvals is performed automatically.
- What happens if the email MCP tool sends an email but the confirmation is lost (network
  timeout after send)? The system MUST log the ambiguous outcome and leave the action file
  in `/Approved/` for manual resolution rather than retrying automatically.
- What happens if the `/Plans/` folder is manually deleted? The planning loop MUST recreate
  it on the next run before writing any plan file.
- What happens if Claude returns a plan with confidence: low? The orchestrator MUST write
  the plan to `/Plans/` for review but NOT proceed to action — it must log that manual
  review is required.

## Requirements *(mandatory)*

### Functional Requirements

**Gmail Watcher**

- **FR-001**: The Gmail Watcher MUST poll the Gmail API at a configurable interval
  (default: 60 seconds) and detect all unread emails in the "Important" label.
- **FR-002**: For each unread Important email not yet processed, the watcher MUST create
  a Markdown action file in `/AI_Employee_Vault/Needs_Action/` with fields: `source: gmail`,
  `sender`, `subject`, `received_at` (ISO 8601), `body_snippet` (first 500 characters),
  `gmail_message_id` (for deduplication), `status: Pending`.
- **FR-003**: The Gmail Watcher MUST deduplicate by `gmail_message_id` — each email MUST
  produce at most one action file across all poll cycles.
- **FR-004**: The watcher MUST read OAuth 2.0 credentials exclusively from environment
  variables or a credentials file path specified by environment variable. Credentials MUST
  NOT appear in any Markdown or vault file.
- **FR-005**: The watcher MUST append all errors to `/Logs/gmail-watcher.log` without
  crashing the polling loop.
- **FR-006**: The watcher MUST auto-create the `/Logs/` folder if absent at startup.

**Planning Loop**

- **FR-007**: When the orchestrator detects a task file in `/Needs_Action/`, it MUST invoke
  the Planning skill before any action decision is made.
- **FR-008**: The Planning skill MUST produce a `PLAN_[task-filename].md` file in `/Plans/`
  containing: task summary, numbered step list, sensitive-action flag, and confidence rating.
- **FR-009**: A plan with `confidence: low` MUST NOT proceed to action — the orchestrator
  MUST log that manual review is required and leave the task in `/Needs_Action/`.
- **FR-010**: Plan generation MUST NOT modify the original task file in `/Needs_Action/`.
- **FR-011**: If `/Plans/` does not exist, the planning skill MUST recreate it before
  writing the plan file.

**HITL Approval Workflow**

- **FR-012**: Any action classified as sensitive in the plan (including all email sends)
  MUST trigger the HITL workflow: the orchestrator writes an approval request file to
  `/Needs_Action/` and halts — it MUST NOT execute the action.
- **FR-013**: The Approval Watcher MUST monitor `/Approved/` and `/Rejected/` for file
  moves and detect transitions within 10 seconds.
- **FR-014**: When a file is detected in `/Approved/`, the orchestrator MUST execute the
  approved action via the appropriate MCP tool and move the file to `/Done/` with a
  confirmation note.
- **FR-015**: When a file is detected in `/Rejected/`, the orchestrator MUST permanently
  cancel the action, archive the file in `/Rejected/`, and log the cancellation.
- **FR-016**: The orchestrator MUST NOT re-queue or duplicate an existing pending approval
  request if it already exists in `/Needs_Action/`.

**Email MCP Integration**

- **FR-017**: All outbound email sends MUST be routed through the registered email MCP
  tool — no direct SMTP or API calls are permitted from orchestrator code.
- **FR-018**: The email MCP tool MUST receive: recipient address, subject, and body text
  as structured parameters, not as a free-form string.
- **FR-019**: On successful send, the MCP tool response MUST be logged to `/Logs/loop.log`
  and the sent action file moved to `/Done/`.
- **FR-020**: On send failure, the orchestrator MUST log the error and leave the action
  file in `/Approved/` for manual retry — automatic retries are NOT permitted in Phase 2.

**Dashboard**

- **FR-021**: After every orchestrator loop cycle, `Dashboard.md` MUST be updated with:
  count of pending approval requests, count of tasks in `/Needs_Action/`, the most recent
  completed activity (timestamp + one-line summary), and a list of any failed actions.
- **FR-022**: Dashboard writes MUST be atomic (temp file → fsync → replace), consistent
  with Phase 1 behavior.
- **FR-023**: Dashboard update failures MUST be logged to `/Logs/loop.log` and MUST NOT
  crash the orchestrator.

### Key Entities

- **EmailActionFile**: A Markdown file in `/Needs_Action/` created by the Gmail Watcher.
  Fields: `source: gmail`, `sender`, `subject`, `received_at`, `body_snippet`,
  `gmail_message_id`, `status`, `has_attachment`.
- **PlanFile**: A Markdown file in `/Plans/` authored by the Planning skill. Named
  `PLAN_[task-filename].md`. Fields: task summary, step list, sensitive-action flag,
  confidence rating.
- **ApprovalRequest**: A Markdown file in `/Needs_Action/` created by the orchestrator
  when a sensitive action is identified. Contains the full proposed action (e.g., email
  draft) for human review. Transitions to `/Approved/` or `/Rejected/` by human.
- **GmailCredential**: OAuth 2.0 token read from environment. Used exclusively by the
  Gmail Watcher. Never written to the vault.
- **ProcessedMessageRegistry**: An append-only record (in `/Logs/gmail-processed.log` or
  similar) tracking `gmail_message_id` values already converted to action files, used for
  deduplication across watcher restarts.
- **EmailSendAction**: A structured record of an outbound email send dispatched via the
  email MCP tool. Fields: recipient, subject, body, sent_at, mcp_tool_response.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new Important Gmail email produces a corresponding action file in
  `/Needs_Action/` within 90 seconds of arrival, with no manual intervention.
- **SC-002**: Every task in `/Needs_Action/` receives a plan file in `/Plans/` within
  one orchestrator loop cycle (target: under 30 seconds per task for normal-length content).
- **SC-003**: No sensitive action (email send) is executed without a corresponding file
  having passed through `/Approved/` — verifiable by cross-checking `/Done/` entries
  against `/Approved/` history.
- **SC-004**: The business owner can approve or reject a pending action by moving a single
  file — no configuration changes, code edits, or terminal commands required.
- **SC-005**: `Dashboard.md` reflects current vault state (pending count, recent activity,
  failures) within one loop cycle of any state change — no stale data visible after a
  completed run.
- **SC-006**: All errors (Gmail API failures, MCP send failures, planning errors) are
  captured in log files with no unhandled crash and no inconsistent vault state left behind.
- **SC-007**: The Gmail Watcher processes the same email exactly once even when restarted
  multiple times — zero duplicate action files across a 24-hour operating window.

## Assumptions

- The business owner has a Google Workspace or personal Gmail account with the Gmail API
  enabled and OAuth 2.0 credentials configured. Phase 2 does not automate Google Cloud
  project setup or OAuth consent screen configuration.
- An email MCP server compatible with the Claude MCP protocol is available and configured
  in `phase-2-silver/`. The specific MCP server implementation is selected during planning.
- Gmail polling (not push/webhook) is used in Phase 2 for simplicity. Near-real-time
  push notifications via Gmail webhooks are deferred to Phase 3.
- The "Important" label in Gmail is the sole filter criterion. No additional label, folder,
  or keyword filters are applied in this phase — the business owner configures Gmail's own
  importance markers to control what the watcher surfaces.
- Email replies drafted by Claude are sent from the business owner's own Gmail address.
  No alias, delegated send, or third-party SMTP is required.
- The orchestrator loop remains on-demand (single invocation per run) in Phase 2. Scheduled
  or daemon-mode execution (e.g., cron, PM2) is a Phase 3 concern.
- All Phase 2 source code and scripts are stored under `/phase-2-silver/` in the project
  repository. Phase 1 code under `/phase-1-bronze/` is not modified.
- The Approval Watcher is a new Python sentinel that monitors `/Approved/` and `/Rejected/`
  using the same watchdog pattern established in Phase 1.
- Claude's Planning skill always recommends `move_to_done` or an email send in Phase 2.
  More complex MCP tool invocations (e.g., LinkedIn, Odoo) are Phase 3 scope.
