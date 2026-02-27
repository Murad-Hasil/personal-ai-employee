# Data Model: Phase 2 — Silver Tier (Functional Assistant)

**Branch**: `002-phase-2-silver` | **Date**: 2026-02-19

---

## Entity 1: EmailActionFile

A Markdown file written by the Gmail Watcher Sentinel to `/AI_Employee_Vault/Needs_Action/`
when a new Important+Unread email is detected.

**Location**: `/AI_Employee_Vault/Needs_Action/email-{sender_slug}-{subject_slug}.md`

**YAML Front-Matter Fields** (7 required + 1 optional):

| Field             | Type    | Required | Description                                              |
|-------------------|---------|----------|----------------------------------------------------------|
| `source`          | string  | YES      | Always `"gmail"`                                         |
| `sender`          | string  | YES      | Full sender email address (`From` header)                |
| `subject`         | string  | YES      | Email subject line (`Subject` header)                    |
| `received_at`     | string  | YES      | ISO 8601 UTC timestamp from `Date` header                |
| `body_snippet`    | string  | YES      | First 500 characters of plain-text body; `(no text body)` if absent |
| `gmail_message_id`| string  | YES      | Gmail API message ID (used for deduplication)            |
| `status`          | string  | YES      | Initial value: `Pending`                                 |
| `has_attachment`  | boolean | YES      | `true` if email has any MIME attachment part             |

**State Transitions**:
```
Pending → [moved by human or orchestrator to Approved/Rejected]
       OR → [orchestrator generates plan, writes PlanFile, writes ApprovalRequest]
```

**Naming Convention**:
- Slugify sender local part (before `@`) and first 5 words of subject.
- Collision: append UTC timestamp suffix `_{YYYYMMDDTHHmmss}`.
- Example: `email-alice-meeting-tomorrow-re-project.md`

**Validation Rules**:
- `gmail_message_id` MUST be unique across all files in `Needs_Action/` + `Done/` (enforced by
  `ProcessedMessageRegistry`).
- `received_at` MUST be ISO 8601 UTC (ends with `Z` or `+00:00`).
- `status` on creation MUST be exactly `Pending`.

---

## Entity 2: PlanFile

A Markdown file written by the Planning Skill to `/AI_Employee_Vault/Plans/`.
Created for every task in `Needs_Action/` before any action is taken.

**Location**: `/AI_Employee_Vault/Plans/PLAN_{task-filename}.md`

**YAML Front-Matter Fields**:

| Field               | Type    | Required | Description                                              |
|---------------------|---------|----------|----------------------------------------------------------|
| `task_file`         | string  | YES      | Filename of the source task in `Needs_Action/`           |
| `planned_at`        | string  | YES      | ISO 8601 UTC timestamp when plan was generated           |
| `confidence`        | string  | YES      | `high`, `medium`, or `low`                               |
| `requires_hitl`     | boolean | YES      | `true` if any sensitive action in the plan               |
| `status`            | string  | YES      | `draft` on creation; `approved` after HITL gate pass     |

**Markdown Body Structure**:
```markdown
## Task Summary
[One paragraph plain-English summary of the task]

## Proposed Steps
1. [Step 1]
2. [Step 2]
...

## Sensitive Actions
[List of any actions requiring HITL approval, or "None" if no sensitive actions]

## Confidence: {high|medium|low}
[Brief rationale for the confidence rating]
```

**Validation Rules**:
- `confidence: low` MUST block orchestrator from proceeding past Read step.
- `PLAN_` prefix MUST match the exact filename of the source task file.
- The file MUST be written atomically (temp → fsync → replace) — same as Dashboard.

---

## Entity 3: ApprovalRequest

A Markdown file written by the orchestrator to `/AI_Employee_Vault/Needs_Action/`
when a sensitive action (e.g., email send) is identified in the plan.
Human moves this to `/Approved/` or `/Rejected/` to gate execution.

**Location**: `/AI_Employee_Vault/Needs_Action/APPROVAL_{action_type}_{source_task}.md`

**YAML Front-Matter Fields**:

| Field            | Type    | Required | Description                                              |
|------------------|---------|----------|----------------------------------------------------------|
| `source_task`    | string  | YES      | Filename of the originating task in `Needs_Action/`      |
| `action_type`    | string  | YES      | e.g., `send_email`                                       |
| `created_at`     | string  | YES      | ISO 8601 UTC when approval request was written           |
| `status`         | string  | YES      | `pending_approval` on creation                           |
| `sensitive`      | boolean | YES      | Always `true` for approval requests                      |

**Markdown Body Structure** (for `send_email` action):
```markdown
## Proposed Action: Send Email

**To**: {recipient}
**Subject**: {subject}
**Body**:

{body text}

---
*Move this file to `/Approved/` to execute. Move to `/Rejected/` to cancel.*
```

**State Transitions**:
```
Needs_Action/ (pending_approval)
  → Approved/  (human move) → orchestrator executes → Done/
  → Rejected/  (human move) → orchestrator cancels → stays in Rejected/
  → deleted without moving  → orchestrator logs WARN, no action
```

**Validation Rules**:
- MUST NOT be re-created if a file with the same `source_task` already exists in `Needs_Action/`.
- `sensitive` MUST always be `true` (approval requests are by definition sensitive).

---

## Entity 4: GmailCredential

OAuth 2.0 credential data for the Gmail API. NOT stored in the vault.

**Storage**: Two files referenced only by environment variables.

| File              | Env Var                    | Contents                              |
|-------------------|----------------------------|---------------------------------------|
| `gcp-oauth.keys.json` | `GOOGLE_CREDENTIALS_PATH` | OAuth2 client secrets (client_id, client_secret) |
| `gmail-token.json` | `GOOGLE_TOKEN_PATH`        | OAuth2 access + refresh token (auto-created on first auth) |

**Validation Rules**:
- Both files MUST be listed in `.gitignore`.
- MUST NOT appear in any Markdown file or vault file.
- `GOOGLE_TOKEN_PATH` file is auto-created by `InstalledAppFlow` on first authenticated run.
- If `GOOGLE_TOKEN_PATH` does not exist, watcher MUST trigger browser-based auth flow.
- If token is expired, `google-auth` library auto-refreshes using the refresh token.

---

## Entity 5: ProcessedMessageRegistry

An append-only text log tracking all `gmail_message_id` values already converted to action
files. Prevents duplicate processing across watcher restarts.

**Location**: `/AI_Employee_Vault/Logs/gmail-processed.log`

**Format**: One `gmail_message_id` per line (plain text, no headers).

```
18a4c92f3d1b0e5c
18a4c92f3d1b0e6d
18a4d001ff2a3c7b
```

**Validation Rules**:
- MUST be written with append mode (`'a'`); NEVER truncated or overwritten.
- Loaded into a Python `set` at watcher startup.
- Before creating any `EmailActionFile`, the `gmail_message_id` MUST be checked against
  the in-memory set.
- After creating the action file, the ID MUST be appended to the log immediately.

---

## Entity 6: EmailSendAction

A record of a completed outbound email send, appended to the `ApprovalRequest` file in
`Done/` after successful dispatch via the Gmail API tool.

**Location**: Appended as a section to the corresponding `ApprovalRequest.md` that was moved
to `/AI_Employee_Vault/Done/`.

**Appended Markdown Block**:
```markdown
## Send Confirmation

**Sent at**: {ISO 8601 UTC timestamp}
**Status**: success | failed
**Gmail API Response**: {message_id or error message}
```

**Validation Rules**:
- `Status: success` MUST only be written when the Gmail API returns a valid message ID.
- `Status: failed` leaves the file in `/Approved/` for manual retry (not moved to Done/).
- The Gmail thread is NOT modified in any other way (no auto-archive, no label removal).

---

## State Machine: Task Lifecycle (Phase 2)

```
[Gmail Inbox — Important+Unread]
        ↓  (Gmail Watcher Sentinel polls every 60s)
[Needs_Action/email-*.md]  status: Pending
        ↓  (Orchestrator — Planning skill)
[Plans/PLAN_email-*.md]   confidence: high|medium|low
        ↓  (confidence=low → STOP, log for manual review)
        ↓  (confidence=high|medium AND requires_hitl=true)
[Needs_Action/APPROVAL_*.md]  status: pending_approval
        ↓  (Human moves to Approved/ or Rejected/)
   ┌────┴────┐
   ↓         ↓
[Approved/] [Rejected/]
   ↓           ↓
[Orchestrator — gmail_tool.py.send_email()]  [Orchestrator — cancel, log]
   ↓
[Done/APPROVAL_*.md + send confirmation]
   ↓
[Dashboard.md updated]
```

---

## Entity Relationship Summary

```
EmailActionFile (1) ──→ (1) PlanFile
EmailActionFile (1) ──→ (0..1) ApprovalRequest
ApprovalRequest (1) ──→ (0..1) EmailSendAction  [on success]
GmailCredential (1) ──→ (*) EmailActionFile     [watcher uses creds]
ProcessedMessageRegistry (*) ──→ (1) set        [in-memory dedup]
```
