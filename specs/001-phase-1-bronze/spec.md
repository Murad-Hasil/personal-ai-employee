# Feature Specification: Phase 1 — Bronze Tier (Foundation)

**Feature Branch**: `001-phase-1-bronze`
**Created**: 2026-02-19
**Status**: Draft
**Input**: User description: "Create the technical specification for Phase 1: Bronze Tier (Foundation)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Vault Ready to Receive Work (Priority: P1)

As the business owner, I want the Obsidian vault to be fully initialized with all canonical
folders and seed documents so that the AI Employee has a structured workspace from day one.

**Why this priority**: Nothing else in any phase can function without a correctly structured
vault. This is the single blocking prerequisite for all other stories in this phase.

**Independent Test**: Run the setup script. Confirm all 9 canonical folders exist under
`/AI_Employee_Vault/`, and that `Dashboard.md`, `Company_Handbook.md`, and `Business_Goals.md`
are present with readable placeholder content.

**Acceptance Scenarios**:

1. **Given** no vault exists, **When** the setup process runs, **Then** all canonical folders
   (`Inbox`, `Needs_Action`, `Plans`, `Approved`, `Rejected`, `Done`, `Logs`, `Accounting`,
   `Briefings`) are created under `/AI_Employee_Vault/`.
2. **Given** the vault is initialized, **When** I open `Dashboard.md`, **Then** I see clearly
   labeled placeholders for bank balance, pending messages count, and active projects list.
3. **Given** the vault is initialized, **When** I open `Company_Handbook.md`, **Then** I see
   an initial Rules of Engagement section covering file naming conventions and task handling.
4. **Given** the vault already exists and setup runs again, **When** all folders already
   exist, **Then** no data is overwritten and setup completes without error.

---

### User Story 2 — File System Watcher Captures Dropped Files (Priority: P2)

As the business owner, I want to drop any file into a monitored local folder and have the
system automatically move it to `/Needs_Action/` with enriched metadata so that the AI
Employee knows what to process next without manual intervention.

**Why this priority**: The File System Watcher is the first "Sense" — without it the AI
Employee has no autonomous way to detect new work. It directly unblocks the minimal loop.

**Independent Test**: Drop a file named `invoice_acme.pdf` into the configured drop folder.
Confirm it appears in `/Needs_Action/` with a companion `invoice_acme.pdf.meta.md` within
5 seconds, and the drop folder is now empty.

**Acceptance Scenarios**:

1. **Given** the watcher is running and a file is dropped into the monitored drop folder,
   **When** the file system event fires, **Then** the file is moved to `/Needs_Action/`
   within 5 seconds of being dropped.
2. **Given** a file is moved to `/Needs_Action/`, **When** the move completes, **Then** a
   companion metadata sidecar (`<filename>.meta.md`) is created in `/Needs_Action/`
   containing: source path, arrival timestamp (ISO 8601), file type, and `status: Pending`.
3. **Given** a file arrives whose name already exists in `/Needs_Action/`, **When** the
   move would collide, **Then** the incoming file is renamed with an ISO timestamp suffix
   before the extension (e.g., `invoice_acme_20260219T143000.pdf`) and placed without error.
4. **Given** the watcher encounters a file it cannot read (permissions error), **When** the
   event fires, **Then** an error entry is appended to `/Logs/watcher.log` and the file
   remains in the drop folder untouched.
5. **Given** the drop folder does not exist at watcher startup, **When** the watcher
   initializes, **Then** it creates the drop folder automatically and logs the creation.

---

### User Story 3 — Minimal Ralph Wiggum Loop: Perceive → Reason → Act (Priority: P3)

As the business owner, I want Claude to read a task from `/Needs_Action/`, reason about it,
and move it to `/Done/` so that I can witness end-to-end autonomous task processing for the
first time.

**Why this priority**: This is the proof-of-concept of the entire product architecture. It
validates that Brain (Claude), Memory (vault), and Senses (watcher) work together before
adding MCP Hands in Phase 2.

**Independent Test**: Place a test task file in `/Needs_Action/`. Run the loop script once.
Confirm the file is in `/Done/` with a Claude-written outcome note appended, and
`Dashboard.md` shows updated pending/completed counts.

**Acceptance Scenarios**:

1. **Given** a task file exists in `/Needs_Action/`, **When** the loop runs, **Then** Claude
   reads the file content and its companion metadata sidecar.
2. **Given** Claude has read the task and it requires no sensitive action, **When** reasoning
   completes, **Then** Claude appends a brief outcome note to the task file and moves it
   to `/Done/`.
3. **Given** the file is moved to `/Done/`, **When** the loop iteration ends, **Then**
   `Dashboard.md` is updated to reflect one fewer pending item and one more completed item.
4. **Given** the loop runs and `/Needs_Action/` is empty, **When** the loop checks for work,
   **Then** the loop exits cleanly and appends a "No tasks found" entry to `/Logs/loop.log`.
5. **Given** a Claude API call fails (timeout or error), **When** the loop handles the
   exception, **Then** the task file remains in `/Needs_Action/` unchanged, the error is
   logged to `/Logs/loop.log`, and the loop exits without moving any files.

---

### Edge Cases

- What happens when a zero-byte file is dropped into the drop folder? The watcher MUST
  move it to `/Needs_Action/` and flag the metadata sidecar with `empty_file: true`.
- What happens if `Dashboard.md` is locked by Obsidian during a loop write attempt? The
  loop MUST log the write failure to `/Logs/loop.log` and continue without crashing.
- What happens if 10 files are dropped within 2 seconds of each other? The watcher MUST
  handle all events without loss, applying collision-safe renaming as needed.
- What happens if the `/Done/` folder is manually deleted between loop runs? The loop MUST
  recreate it before moving the task file, rather than crashing.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST create all canonical vault folders under `/AI_Employee_Vault/`
  if they do not already exist: `Inbox`, `Needs_Action`, `Plans`, `Approved`, `Rejected`,
  `Done`, `Logs`, `Accounting`, `Briefings`.
- **FR-002**: The system MUST create `Dashboard.md` with clearly labeled placeholders for:
  bank balance, pending messages count, and active projects list.
- **FR-003**: The system MUST create `Company_Handbook.md` with an initial Rules of
  Engagement section covering: file naming conventions (lowercase-hyphenated), folder routing
  rules, and the task status lifecycle (`Pending` → `In Progress` → `Done`).
- **FR-004**: The system MUST create `Business_Goals.md` with a placeholder strategic goals
  section for the owner to populate.
- **FR-005**: The vault setup MUST be idempotent — running it multiple times on an
  already-initialized vault MUST NOT overwrite existing content.
- **FR-006**: The File System Watcher MUST monitor a drop folder path sourced from an
  environment variable (not hardcoded).
- **FR-007**: The watcher MUST move any newly detected file from the drop folder to
  `/AI_Employee_Vault/Needs_Action/` within 5 seconds of the file system event.
- **FR-008**: The watcher MUST generate a companion metadata sidecar
  (`<original-filename>.meta.md`) in `/Needs_Action/` for each moved file, containing:
  `source`, `arrived_at` (ISO 8601 timestamp), `file_type`, `status: Pending`.
- **FR-009**: The watcher MUST handle file name collisions by appending an ISO 8601
  compact timestamp suffix before the file extension.
- **FR-010**: The watcher MUST auto-create the drop folder if it does not exist at startup.
- **FR-011**: The watcher MUST append all errors to `/AI_Employee_Vault/Logs/watcher.log`
  without crashing the watcher process.
- **FR-012**: The loop script MUST follow the Perception → Reasoning → Action pattern:
  read the oldest task from `/Needs_Action/`, pass it to Claude, then execute the action.
- **FR-013**: The loop MUST append a Claude-authored outcome note to the task file before
  moving it to `/Done/`.
- **FR-014**: The loop MUST update `Dashboard.md` after each task is processed to reflect
  current pending and completed counts.
- **FR-015**: The loop MUST append each iteration's outcome to `/AI_Employee_Vault/Logs/loop.log`
  with: ISO timestamp, task filename, action taken, and result summary.
- **FR-016**: The loop MUST exit cleanly with a log entry when `/Needs_Action/` is empty
  and no tasks require processing.
- **FR-017**: The loop MUST NOT move any file to `/Done/` if the Claude API call fails;
  it MUST leave the task unchanged in `/Needs_Action/` and log the error.
- **FR-018**: The loop MUST recreate `/Done/` if the folder is absent at the time of a
  move, rather than raising an unhandled error.

### Key Entities

- **VaultFolder**: A named directory within `/AI_Employee_Vault/`. Has a canonical name,
  defined purpose, and lifecycle role (input, processing queue, output, archive, audit).
- **TaskFile**: A file placed in `/Needs_Action/` awaiting processing. Has a filename,
  content, and an associated metadata sidecar. Lifecycle: `Pending` → `In Progress` → `Done`.
- **MetadataSidecar**: A Markdown file (`<filename>.meta.md`) co-located with a TaskFile.
  Fields: `source` (original path), `arrived_at` (ISO 8601), `file_type`, `status`.
- **DashboardState**: The current snapshot written into `Dashboard.md`. Fields: pending
  task count, completed task count, and active project list.
- **LogEntry**: An append-only record in a log file. Fields: ISO timestamp, event type,
  file reference, outcome message.
- **DropFolder**: The externally-configured local directory the watcher monitors. Kept
  separate from the vault to isolate raw input from processed state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Vault setup completes in under 10 seconds and produces all 9 canonical folders
  and 3 seed documents without manual file creation.
- **SC-002**: A file dropped into the monitored drop folder appears in `/Needs_Action/` with
  its metadata sidecar within 5 seconds, measured from file creation to vault placement.
- **SC-003**: The loop processes a test task end-to-end (drop → `/Needs_Action/` → Claude
  read → `/Done/`) in a single on-demand run without human intervention.
- **SC-004**: `Dashboard.md` reflects accurate pending and completed counts immediately
  after each loop run, verified by reading the file after the loop exits.
- **SC-005**: All errors (watcher failures, loop API errors) are captured in log files;
  no error produces an unhandled crash or leaves the vault in an inconsistent state.
- **SC-006**: The watcher handles 10 files dropped within a 2-second window without losing
  any file, producing a collision error, or missing any file system event.

## Assumptions

- The Obsidian application is installed locally and the vault path is known to the operator.
  This phase does not automate Obsidian installation or configuration.
- The business owner manually places files in the drop folder for Phase 1. Automated
  email or web ingestion is out of scope until Phase 2.
- A valid Claude API key is available via the `ANTHROPIC_API_KEY` environment variable.
- The drop folder and vault reside on the same local filesystem; network-mounted drives
  are not a requirement for this phase.
- The Phase 1 loop runs on-demand (single invocation per run). Scheduled or daemon-mode
  execution is a Phase 2 concern.
- No HITL approval workflow is triggered in Phase 1 — all tasks are treated as
  non-sensitive for the purposes of this proof-of-concept phase.
- All Phase 1 source code and design files are stored under `/phase-1-bronze/` in the
  project repository, not mixed with vault content.
