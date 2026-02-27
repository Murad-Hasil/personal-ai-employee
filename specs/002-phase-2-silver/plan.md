# Implementation Plan: Phase 2 — Silver Tier (Functional Assistant)

**Branch**: `002-phase-2-silver` | **Date**: 2026-02-19 | **Spec**: `specs/002-phase-2-silver/spec.md`
**Input**: Feature specification from `specs/002-phase-2-silver/spec.md`

---

## Summary

Phase 2 adds Gmail awareness, planning, and controlled email replies to the AI Employee.
The Gmail Watcher Sentinel polls every 60 seconds and converts Important+Unread emails into
vault action files. The orchestrator loop is extended with a Planning skill (Claude generates
an explicit plan before acting) and a strengthened HITL gate (approval requests for email sends).
An Approval Watcher Sentinel monitors `/Approved/` and `/Rejected/` for human decisions.
Email replies are dispatched via the Gmail API (registered as a Claude tool). All Phase 1
code remains unchanged; Phase 2 lives entirely under `phase-2-silver/`.

---

## Technical Context

**Language/Version**: Python 3.12 (pinned via `uv python pin 3.12`)
**Primary Dependencies**:
- `anthropic` — Claude SDK (non-streaming `messages.create` with tool-use)
- `watchdog` — File system event monitoring for Approval Watcher
- `google-api-python-client>=2.100.0` — Gmail API client
- `google-auth-oauthlib>=1.2.0` — OAuth 2.0 `InstalledAppFlow` for local script auth
- `google-auth-httplib2>=0.2.0` — HTTP adapter for google-auth
- `python-dotenv` — Environment variable loading

**Storage**: Local Obsidian vault (`/AI_Employee_Vault/`) — all state in Markdown files.
No database. Append-only log files for `gmail-processed.log` and approval signals.

**Testing**: `pytest` (unit tests for each new skill module)

**Target Platform**: Linux (WSL2) — local-first; no cloud required except Gmail API and Anthropic API calls.

**Project Type**: Single Python project under `phase-2-silver/`

**Performance Goals**:
- Gmail Watcher: new Important emails detected within 90 seconds (60s poll + processing)
- Approval detection: within 10 seconds (watchdog on `/Approved/`)
- Orchestrator loop: one cycle under 30 seconds for typical task

**Constraints**:
- All Phase 1 code (`phase-1-bronze/`) MUST NOT be modified
- No MCP server process — Claude tools registered as Python functions in `actions.py`
- `client_secret` and `token.json` MUST be gitignored (security fix required before first commit)
- Each new Python file MUST NOT exceed 200 lines (constitution modularity rule)

---

## Constitution Check

*GATE: Must pass before implementation begins.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Four-Layer Architecture | PASS | Gmail Watcher = Senses layer. Brain (Claude) = Planning + Decision. MCP tool (send_email registered as Claude tool) = Hands. Vault = Memory. |
| II. Local-First Data Sovereignty | PASS | All state in `/AI_Employee_Vault/`. Gmail credentials NOT in vault. Gmail API reads are ephemeral (not stored beyond action files). |
| III. Secrets Hygiene | **ACTION REQUIRED** | `gcp-oauth.keys.json` is in project root and NOT gitignored. Must add to `.gitignore` before first commit. `gmail-token.json` must also be gitignored. All credential paths in `.env` only. |
| IV. HITL Safety Gate | PASS | All email sends require `APPROVAL_*.md` in `Approved/`. Approval Watcher detects within 10s. No code path bypasses the gate. |
| V. Modular Agent Skills | PASS | New skills: `planner.py` (planning), `gmail_tool.py` (send_email), `approval_watcher_sentinel.py`, `gmail_watcher_sentinel.py`. Each has single responsibility. |
| VI. Ralph Wiggum Loop | PASS | Watch → Read → Decide (Plan + Brain) → Gate (HITL) → Act (Gmail tool) → Write (Dashboard). Planning step inserted between Read and Decide. |

**Constitution Check Result**: CONDITIONAL PASS — implementation may begin after Principle III
violation is resolved (add `gcp-oauth.keys.json` and `gmail-token.json` to `.gitignore`).

---

## Project Structure

### Documentation (this feature)

```text
specs/002-phase-2-silver/
├── plan.md              # This file
├── spec.md              # Feature requirements (completed)
├── research.md          # Phase 0 output (completed)
├── data-model.md        # Phase 1 output (completed)
├── quickstart.md        # Phase 1 output (completed)
├── contracts/
│   └── file-contracts.md  # File schemas + function signatures
└── tasks.md             # Phase 2 output (/sp.tasks — NOT yet created)
```

### Source Code

```text
phase-2-silver/
├── pyproject.toml
├── .python-version              # 3.12
├── .env.example
├── .gitignore                   # Includes gcp-oauth.keys.json, gmail-token.json
├── gmail_watcher.py             # Entry point: starts Gmail Watcher sentinel
├── approval_watcher.py          # Entry point: starts Approval Watcher sentinel
├── run_orchestrator.py          # Entry point: runs one orchestrator loop cycle
├── sentinels/
│   ├── __init__.py
│   ├── gmail_watcher_sentinel.py    # Gmail polling sentinel (≤200 lines)
│   └── approval_watcher_sentinel.py # Approved/Rejected folder watcher (≤200 lines)
└── orchestrator/
    ├── __init__.py
    ├── vault.py                 # Vault class (extended from Phase 1 pattern)
    ├── vault_setup.py           # Idempotent vault init (Phase 1 compatible)
    ├── brain.py                 # Claude API — action decision (≤200 lines)
    ├── planner.py               # Claude API — plan generation (≤200 lines) ← NEW
    ├── hitl.py                  # HITL gate + approval request writer (≤200 lines)
    ├── actions.py               # Action dispatcher + send_email tool registration (≤200 lines)
    ├── gmail_tool.py            # Gmail send_email API wrapper (≤200 lines) ← NEW
    ├── orchestrator.py          # Master loop — extended Ralph Wiggum (≤200 lines)
    └── prompts/
        ├── system.md            # Brain system prompt (action decisions)
        └── planner.md           # Planner system prompt ← NEW
```

**Structure Decision**: Single-project layout (Option 1), parallel to `phase-1-bronze/`.
Each sentinel and orchestrator module is a standalone Python file with single responsibility.
No shared package between phases — code is copied and extended, not imported cross-phase.

---

## Complexity Tracking

No constitution violations that require justification. The Principle III violation
(ungitignored credentials file) is an existing state issue, not a design decision.

---

## Key Architectural Decisions

### ADR-P2-01: Claude Tool-Use vs. External MCP Process for Email Send

**Decision**: Register `send_email` as a Claude tool function using the Anthropic SDK's
`tools` parameter in `messages.create()`. No external MCP server process.

**Rationale**: Phase 2 is a local script — no process manager (PM2, systemd) is in scope
until Phase 3. Running a separate Node.js MCP server process for email adds setup complexity
(Node.js runtime, npm, `mcp` binary) with no benefit. The Anthropic SDK's tool-use API
provides identical semantics: Claude emits a `tool_use` content block; the orchestrator
dispatches to `gmail_tool.py.send_email_reply()`; the result is returned as a `tool_result`
message. The `mcp-tool-registry.md` abstraction is preserved — the tool is documented there
as `gmail-mcp.send_email` even though it runs in-process in Phase 2.

### ADR-P2-02: Planning Before Action

**Decision**: Insert a mandatory `planner.py` call between the `READ` and `DECIDE` steps,
making `Plans/PLAN_*.md` a required artifact before any action proceeds.

**Rationale**: The spec (US2) and constitution (Principle VI) require the loop to be auditable.
Without a written plan, the business owner cannot review Claude's reasoning. Plans with
`confidence: low` halt execution automatically — a safety property that requires the plan
to exist before the decision step can run.

### ADR-P2-03: Approval Signal File vs. Inter-Process Queue

**Decision**: Approval Watcher writes to `/Logs/approval-signals.log` (append-only signal
file). Orchestrator reads new lines each loop iteration using a file offset.

**Rationale**: The simplest crash-safe IPC mechanism for two Python processes that don't
need to run simultaneously. The orchestrator is on-demand (not a daemon in Phase 2), so a
shared queue would not persist across invocations. The signal file is naturally persistent
and readable in Obsidian. The offset approach ensures each signal is processed exactly once.

### ADR-P2-04: Deduplication via Append-Only Registry File

**Decision**: `/Logs/gmail-processed.log` — one `gmail_message_id` per line, loaded into
a Python `set` at startup.

**Rationale**: No database overhead. Crash-safe (append-only). Survives watcher restarts.
O(1) lookup. Matches Phase 1 pattern of append-only log files. For Phase 2 volumes
(< 100 emails/day), a flat file set easily handles the load.

---

## Implementation Phases (for `/sp.tasks`)

### Phase 1: Setup
- `pyproject.toml`, `uv` environment, dependencies, `.gitignore` (with credential file entries)
- `.env.example` with all required vars
- `phase-2-silver/` directory structure (sentinels/, orchestrator/, orchestrator/prompts/)
- Security fix: add `gcp-oauth.keys.json` to project-root `.gitignore`

### Phase 2: Foundational
- `vault.py` (extended Vault class — new methods: `write_plan`, `list_pending_approvals`,
  `update_dashboard_v2`, `read_approval_signals`)
- `vault_setup.py` (idempotent — no changes needed if Phase 1 vault already initialized)

### Phase 3: User Story 1 — Gmail Watcher
- `sentinels/gmail_watcher_sentinel.py` — Gmail polling, EmailActionFile creation,
  ProcessedMessageRegistry deduplication
- `gmail_watcher.py` — entry point
- One-time OAuth auth flow documentation/setup

### Phase 4: User Story 2 — Planning Loop
- `orchestrator/prompts/planner.md` — Planner system prompt
- `orchestrator/planner.py` — `generate_plan()` function, atomic plan file write
- Integration into `orchestrator.py` between READ and DECIDE steps

### Phase 5: User Story 3 — HITL Approval Gate
- `sentinels/approval_watcher_sentinel.py` — watches `/Approved/` + `/Rejected/`
- `approval_watcher.py` — entry point
- Extended `orchestrator/hitl.py` — `write_approval_request()` + `is_sensitive()` update
- Orchestrator loop — reads `/Logs/approval-signals.log` each iteration

### Phase 6: User Story 4 — Email Send via Gmail Tool
- `orchestrator/gmail_tool.py` — `send_email_reply()` Gmail API wrapper
- Extended `orchestrator/actions.py` — registers `send_email` Claude tool, handles `tool_use` response
- Extended `orchestrator/brain.py` — passes `tools=[SEND_EMAIL_TOOL]` for relevant tasks

### Phase 7: User Story 5 — Enhanced Dashboard
- Extended `vault.update_dashboard_v2()` — pending approvals count, recent activity, failures
- Integration: orchestrator calls `update_dashboard_v2()` at end of every loop cycle

### Phase 8: Integration Tests + Polish
- End-to-end test: Gmail email → Plan file → Approval request → (manual approve) → Email sent → Done/
- Deduplication test: same email processed once across two poll cycles
- Rejection test: approval moved to Rejected/ → action cancelled
- Secret scan: no credentials in any `.py` or `.md` file
- Line count check: all modules ≤ 200 lines

---

## Risk Analysis

1. **Gmail OAuth token expiry**: Refresh tokens can be revoked if the user changes Gmail
   password, revokes app access in Google Account settings, or the token is unused for 6 months.
   *Mitigation*: Wrap API calls in a try/except for `RefreshError`; log CRITICAL and halt the
   watcher cleanly (don't silently drop emails). Re-auth is a one-command fix (`--auth-only`).

2. **Approval signal file grows unboundedly**: `/Logs/approval-signals.log` is append-only
   with no rotation. For Phase 2 volumes this is acceptable; monitor file size.
   *Mitigation*: Log rotation deferred to Phase 3. Phase 2 runs at low volume.

3. **Plan file write race if orchestrator runs twice simultaneously**: Two orchestrator
   invocations processing the same task could both write the same `PLAN_*.md`.
   *Mitigation*: Check for existing plan file before calling `planner.py`. If plan exists,
   skip planning step and proceed to Gate/Act. Orchestrator is on-demand (not a daemon),
   so simultaneous runs require manual action by the user.
