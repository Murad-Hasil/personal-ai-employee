# Research: Phase 2 — Silver Tier (Functional Assistant)

**Branch**: `002-phase-2-silver` | **Date**: 2026-02-19
**Status**: Complete — all unknowns resolved

---

## Decision 1: Gmail API Auth Strategy

**Decision**: `google-api-python-client` + `google-auth-oauthlib` with `InstalledAppFlow`
and a persisted `token.json` file. Credential file path stored in env vars.

**Rationale**: The project already has `gcp-oauth.keys.json` in the project root (OAuth 2.0
"installed app" credentials for a local desktop client). `InstalledAppFlow.from_client_secrets_file()`
performs the one-time browser-based consent flow and persists the resulting token (including
refresh token) to `token.json`. On subsequent runs, the library automatically refreshes the
access token from the refresh token — no browser interaction required. This is the correct
pattern for a local daemon or cron-style script.

**Credential path env vars** (already defined in `mcp-tool-registry.md`):
- `GOOGLE_CREDENTIALS_PATH` — absolute path to the OAuth client secrets JSON
- `GOOGLE_TOKEN_PATH` — absolute path to the persisted token JSON (auto-created on first auth)

**Security note**: `gcp-oauth.keys.json` is currently in the project root and is NOT in
`.gitignore`. This MUST be fixed before any commit — the `client_secret` field is sensitive.
Recommended fix: add `gcp-oauth.keys.json` to `.gitignore` and reference it only via
`GOOGLE_CREDENTIALS_PATH` env var.

**Dependencies to add** (in `phase-2-silver/`):
```
google-api-python-client>=2.100.0
google-auth-oauthlib>=1.2.0
google-auth-httplib2>=0.2.0
```

**Alternatives considered**:
- `google-auth` service account: Requires domain-wide delegation or Google Workspace admin;
  not suitable for a personal Gmail account.
- `gmail` PyPI package (unofficial wrappers): Unmaintained; no active community support.

---

## Decision 2: Gmail Query Filter for "Important + Unread"

**Decision**: Gmail API query string `label:important is:unread`

**Rationale**: Gmail's `label:important` filter maps to Gmail's internal "Important" marker
(the yellow tag set by Gmail's AI or by the user). `is:unread` restricts to unread messages
only. The API endpoint is `service.users().messages().list(userId='me', q='label:important is:unread')`.
To retrieve full message content (sender, subject, received_at, body snippet), call
`service.users().messages().get(userId='me', id=msg_id, format='full')` and parse the payload
headers and body parts.

**Fields extracted per email**:
- `sender`: `From` header
- `subject`: `Subject` header
- `received_at`: `Date` header (parse to ISO 8601)
- `body_snippet`: first 500 chars of first `text/plain` part
- `gmail_message_id`: `id` field from list response (used for deduplication)
- `has_attachment`: presence of `multipart/mixed` MIME type in payload

**Alternatives considered**:
- `inboxsdk` / other browser-based approaches: Require a Chrome extension; incompatible with
  Python daemon.
- Polling via Gmail push notifications (webhooks): Requires a public HTTPS endpoint for
  Cloud Pub/Sub — deferred to Phase 3 per spec assumption.

---

## Decision 3: Deduplication Strategy for Gmail Watcher

**Decision**: Append-only `ProcessedMessageRegistry` file at
`/AI_Employee_Vault/Logs/gmail-processed.log`, storing one `gmail_message_id` per line.
Loaded into a Python `set` on startup; checked before creating each action file.

**Rationale**: Simple, file-based, crash-safe. On restart, the full set is rebuilt from the
log file — no in-memory state is lost. Append-only means no partial writes can corrupt the
registry. A `set` lookup is O(1). For Phase 2 volumes (< 100 emails/day), this is more
than sufficient.

**Alternatives considered**:
- SQLite database: Overkill for Phase 2 volume; breaks local-first simplicity.
- In-memory dict (no persistence): Duplicates occur after watcher restart — violates SC-007.
- Checking `Needs_Action/` for existing files: Fragile — files may have been moved to `Done/`.

---

## Decision 4: MCP Email Tool Strategy

**Decision**: Claude tool-use with a **custom thin wrapper** around `gmail-mcp` Python module.
Not an external MCP server process — instead, register a Python function as a Claude tool
using the Anthropic SDK's tool-use API (`tools` parameter in `messages.create()`). The tool
function calls the Gmail API directly to send a reply.

**Rationale**: The `mcp-tool-registry.md` already defines `gmail-mcp` with `send_email` as a
HITL-required sensitive tool. In Phase 2, rather than running a separate MCP server process
(complex setup), the orchestrator registers a `send_email` tool function directly in the
`client.messages.create(tools=[...])` call. Claude responds with a `tool_use` block; the
orchestrator dispatches to the Python function; the result is returned as a `tool_result`
message. This is identical in interface to a true MCP server but requires no additional process.

**Tool definition schema**:
```json
{
  "name": "send_email",
  "description": "Send an email reply via Gmail",
  "input_schema": {
    "type": "object",
    "properties": {
      "to": {"type": "string"},
      "subject": {"type": "string"},
      "body": {"type": "string"},
      "thread_id": {"type": "string", "description": "Gmail thread ID for reply threading"}
    },
    "required": ["to", "subject", "body"]
  }
}
```

**HITL enforcement**: The orchestrator's `hitl.py` checks `decision.get("sensitive", False)`;
all `send_email` tool calls are classified as sensitive and routed through the
`Needs_Action/` → `Approved/` gate before Claude's tool_use block is dispatched.

**Alternatives considered**:
- External MCP server (Node.js `mcp-server-gmail`): Requires Node.js runtime, `npx` setup,
  and a separate process; unnecessary for Phase 2.
- Direct SMTP (smtplib): Cannot use Gmail OAuth2 without `google-auth`; less auditable.
- `google-generativeai` Gmail extension: Not compatible with Claude SDK.

---

## Decision 5: Approval Watcher Implementation

**Decision**: Second `watchdog` Observer in a dedicated `approval_watcher.py` sentinel,
monitoring both `/AI_Employee_Vault/Approved/` and `/AI_Employee_Vault/Rejected/`.
Uses `on_created` + `on_moved` events (files are moved by the human, so `on_moved`
fires with `dest_path` in the target folder).

**Rationale**: The same watchdog pattern from Phase 1 (`file_system_sentinel.py`) is proven
and fits the constitution's "Senses" layer. A dedicated sentinel keeps concerns separate
(Phase 1 sentinel watches drop folder; Phase 2 sentinel watches approval folders). Using
`on_moved` is correct because the human action is a folder move in their OS file manager or
Obsidian — watchdog on Linux (inotify) fires `DirMovedEvent` / `FileMovedEvent` for moves.

**Logic**:
1. `on_moved` fires with `event.dest_path` in `Approved/` → write a trigger file to
   `Needs_Action/` signalling `approved: [filename]` OR directly update an
   `ApprovalState` dict in the orchestrator via a shared queue.
2. Simpler approach: Write `APPROVED_[original_file].md` sentinel file to a watched
   `Inbox/` sub-path, letting the main orchestrator loop pick it up.
3. **Selected**: Use a `multiprocessing.Queue` or shared file approach — write a simple
   `approval-ready.signal` file to `AI_Employee_Vault/Logs/` that the orchestrator polls
   each loop iteration. This avoids inter-process communication complexity.

**Alternatives considered**:
- Polling `/Approved/` directory every 5s in the main orchestrator loop: Simpler but
  introduces 5s latency vs. < 1s with watchdog (spec requires ≤ 10s detection).
- Unix domain socket: Over-engineered for Phase 2.

---

## Decision 6: Planning Skill Implementation

**Decision**: A new `planner.py` Agent Skill module in `phase-2-silver/orchestrator/`
that calls Claude with a planning-specific system prompt and returns a structured JSON plan.
Plan is written to `/Plans/PLAN_[task-filename].md` before any action step.

**Rationale**: Separating the planning call from the action decision call (brain.py) makes
each step independently auditable and testable. The planner uses a distinct system prompt
that requests a multi-step plan rather than a single action decision. The plan JSON is
stored as Markdown (human-readable) in `/Plans/` — visible in Obsidian.

**Plan JSON schema** (embedded in Markdown as a YAML/JSON front-matter block):
```json
{
  "task_summary": "string",
  "steps": ["string"],
  "sensitive_actions": ["string"],
  "confidence": "high|medium|low",
  "requires_hitl": true|false
}
```

**Alternatives considered**:
- Extending `brain.py` with a planning mode parameter: Reduces modularity; violates
  Principle V (Modular Agent Skills).
- Storing plans as JSON files only: Less readable in Obsidian; YAML front-matter is
  the established vault convention.

---

## Decision 7: Project Structure for Phase 2

**Decision**: Parallel structure to `phase-1-bronze/` under `phase-2-silver/`

```
phase-2-silver/
├── pyproject.toml
├── .python-version
├── .env.example
├── gmail_watcher.py          # Entry point: starts Gmail Watcher sentinel
├── approval_watcher.py       # Entry point: starts Approval Watcher sentinel
├── run_orchestrator.py       # Entry point: runs one orchestrator loop cycle
├── sentinels/
│   ├── __init__.py
│   ├── gmail_watcher_sentinel.py   # Gmail polling sentinel
│   └── approval_watcher_sentinel.py # Approved/Rejected folder watcher
└── orchestrator/
    ├── __init__.py
    ├── vault.py               # Vault class (extended from Phase 1)
    ├── vault_setup.py         # Idempotent vault init (Phase 1 compatible)
    ├── brain.py               # Claude API wrapper (action decisions)
    ├── planner.py             # Claude API wrapper (plan generation) ← NEW
    ├── hitl.py                # HITL sensitivity gate (extended)
    ├── actions.py             # Action dispatcher (extended for send_email)
    ├── gmail_tool.py          # send_email tool implementation ← NEW
    ├── orchestrator.py        # Master loop (extended for planning + approval)
    └── prompts/
        ├── system.md          # Brain system prompt (action decisions)
        └── planner.md         # Planner system prompt ← NEW
```

**Rationale**: Phase 1 code is not modified (per spec assumption 7). Phase 2 is a clean
folder with its own `pyproject.toml` and venv. Shared logic (vault.py pattern) is copied
and extended, not imported cross-phase — avoids cross-phase coupling.

**Alternatives considered**:
- Shared `common/` package between phases: Creates cross-phase coupling; constitution
  requires explicit planning and documentation for shared utilities.
- Monorepo with single `src/`: Premature; phases have different dependency sets.

---

## Decision 8: Security Fix — gcp-oauth.keys.json

**Decision**: Add `gcp-oauth.keys.json` to `.gitignore` immediately. Reference only via
`GOOGLE_CREDENTIALS_PATH` env var. The existing file in the project root is the OAuth
client secrets file for the GCP project `gen-lang-client-0329180837` (already provisioned
by the user).

**Action required**: This fix MUST be implemented before the first Phase 2 commit.

**Alternatives considered**: None — leaking OAuth client secrets in version control is
a security violation per Constitution Principle III.
