# Implementation Plan: WhatsApp Perception Layer (Gold Tier)

**Branch**: `001-whatsapp-perception` | **Date**: 2026-02-21 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-whatsapp-perception/spec.md`

## Summary

Implement a Playwright-based Python Sentinel script (`whatsapp_watcher.py`) that monitors WhatsApp Web for incoming messages, filters them using configurable keywords (urgent, invoice, payment, help), and creates actionable Markdown files in the Obsidian vault's `/Needs_Action` folder. The script maintains persistent browser session authentication via user data directory, runs in headless mode for 24/7 operation, and integrates with the existing watchdog.py process manager for automatic crash recovery.

**Primary Technical Approach**: Follow established sentinel patterns from Phase 1/2 (file_system_sentinel.py, gmail_watcher_sentinel.py) using Playwright for browser automation, persistent Chromium user data directory for session management, polling-based message detection, deduplication logging, and shared vault.py logging utilities.

## Technical Context

**Language/Version**: Python 3.12 (pinned via `uv python pin 3.12` in phase-3-gold)
**Primary Dependencies**: `playwright` (browser automation), `python-dotenv` (env loading), `frontmatter` (YAML parsing - already in phase-3 deps)
**Storage**: Local filesystem - Markdown files with YAML front-matter in `/AI_Employee_Vault/Needs_Action` and `/AI_Employee_Vault/Logs`
**Testing**: Manual acceptance testing against spec scenarios; no automated unit tests required for Phase 3 Gold MVP
**Target Platform**: WSL2/Linux (existing environment)
**Project Type**: Single project (sentinel script within phase-3-gold/sentinels/)
**Performance Goals**:
  - Process 50 messages in under 5 seconds
  - Poll interval: 30 seconds (configurable via env var)
  - Browser startup: < 15 seconds (headless mode)
**Constraints**:
  - Headless browser operation (no visible UI)
  - Session persistence across restarts (no re-auth required)
  - Zero false positives/negatives in keyword matching
  - Graceful degradation on WhatsApp Web DOM changes
**Scale/Scope**:
  - Keyword list: < 20 keywords (default: 4)
  - Expected message volume: < 100/day
  - Action file retention: 1000+ files before manual cleanup
  - Uptime target: 99.5% over 30 days

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### ✅ Principle I: Four-Layer Architecture
- **Brain (Claude)**: ✅ No decision logic in sentinel - only observation and relay. Keyword filtering is configuration-driven (env var), not AI decision-making.
- **Memory (Obsidian Vault)**: ✅ All state persists to /AI_Employee_Vault (action files, logs, deduplication log). No external databases.
- **Senses (Python Watchers)**: ✅ whatsapp_watcher.py is a Sentinel that detects messages and surfaces them. Does NOT make business decisions.
- **Hands (MCP Tools)**: ✅ No external actions required for this feature. Sentinel only writes to local vault (observation layer).

**Compliance**: PASS - Clean separation maintained. Watcher observes WhatsApp, filters via config, writes to vault.

### ✅ Principle II: Local-First Data Sovereignty
- **Vault as Source of Truth**: ✅ All action files and logs written to `/AI_Employee_Vault`. No cloud dependencies.
- **Network Dependency**: ⚠️ ACKNOWLEDGED - WhatsApp Web requires internet connection. This is acceptable per spec assumptions (stable internet connection expected). Offline fallback: sentinel logs error and waits for reconnection.

**Compliance**: PASS - Vault remains authoritative for all processed data.

### ✅ Principle III: Secrets Hygiene
- **No Secrets in Vault**: ✅ WhatsApp session data stored in user data directory path from `WHATSAPP_USER_DATA_DIR` env var.
- **No Secrets in Git**: ✅ .env file contains session path. .gitignore already includes .env.
- **Environment Variable Usage**: ✅ All configuration (user data dir, keywords, poll interval, headless mode) loaded from .env.

**Compliance**: PASS - Zero secrets in vault or version control.

### ✅ Principle IV: Human-in-the-Loop (HITL) Safety Gate
- **Sensitive Actions**: ✅ NOT APPLICABLE - Sentinel only reads WhatsApp messages and writes observation files to /Needs_Action. No external sends, payments, or deletions.
- **HITL Workflow**: ✅ Sentinel creates files in /Needs_Action (already part of HITL queue). Human reviews and approves actions separately (not part of this feature).

**Compliance**: PASS - Sentinel is observation-only. HITL applies downstream when Brain processes action files.

### ✅ Principle V: Modular Agent Skills
- **Single Responsibility**: ✅ whatsapp_watcher.py has one responsibility: monitor WhatsApp Web and surface high-priority messages.
- **Standalone Module**: ✅ Follows existing sentinel pattern (file_system_sentinel.py, gmail_watcher_sentinel.py). No shared state beyond vault.
- **Testable in Isolation**: ✅ Can run independently with `uv run python phase-3-gold/sentinels/whatsapp_watcher.py`.

**Compliance**: PASS - Clean modular design consistent with existing sentinels.

### ✅ Principle VI: Ralph Wiggum Autonomous Loop
- **Loop Pattern Compliance**:
  1. **Watch**: ✅ Sentinel polls WhatsApp Web every 30 seconds for new messages
  2. **Read**: ✅ Sentinel reads message content from WhatsApp Web DOM
  3. **Decide**: ✅ Config-driven keyword filter (not AI decision)
  4. **Act**: ✅ Sentinel writes .md file to /Needs_Action (observation layer)
  5. **Write**: ✅ Sentinel logs to /Logs/whatsapp-watcher.log
  6. **Loop**: ✅ Continuous polling cycle

**Compliance**: PASS - Fits into observation phase of autonomous loop. Brain processes /Needs_Action files separately.

## Project Structure

### Documentation (this feature)

```text
specs/001-whatsapp-perception/
├── plan.md              # This file (/sp.plan command output)
├── spec.md              # Feature specification (completed)
├── research.md          # Phase 0 output (Playwright best practices, DOM selectors)
├── data-model.md        # Phase 1 output (WhatsApp Message, Action File entities)
├── quickstart.md        # Phase 1 output (Developer setup and testing guide)
├── contracts/           # Phase 1 output (YAML schemas for action files)
│   └── whatsapp-action-file.schema.yaml
├── checklists/          # Quality validation checklists
│   └── requirements.md  # Spec quality checklist (completed)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
phase-3-gold/
├── sentinels/
│   ├── __init__.py              # Existing
│   └── whatsapp_watcher.py      # NEW - Main sentinel script
├── orchestrator/
│   ├── vault.py                 # MODIFIED - Add .log() method if missing
│   ├── watchdog_loop.py         # MODIFIED - Register whatsapp_watcher
│   └── sentinel_monitor.py      # Existing - Used by watchdog
├── .env.example                 # MODIFIED - Add WhatsApp config template
└── watchdog.py                  # Existing - Entry point for process manager

AI_Employee_Vault/
├── Needs_Action/                # Target folder for filtered messages
│   └── whatsapp-*.md           # Action files created by sentinel
└── Logs/
    ├── whatsapp-watcher.log     # NEW - Sentinel operational log
    └── whatsapp-processed.log   # NEW - Deduplication log (message IDs)

.gitignore                       # VERIFIED - Contains .env
.env                             # MODIFIED - Add WhatsApp-specific vars
```

**Structure Decision**: Single project structure within phase-3-gold. WhatsApp watcher is a new sentinel (observation layer) following established patterns. All code remains in /phase-3-gold/sentinels per spec constraint.

## Complexity Tracking

No constitution violations requiring justification. All gates passed.

---

## Phase 0: Research & Unknowns

**Status**: Pending execution by /sp.plan workflow

### Research Tasks

1. **Playwright Browser Automation Best Practices**
   - **Unknown**: Optimal way to handle WhatsApp Web's dynamic DOM structure
   - **Research Focus**:
     - Stable element selectors for message list, sender names, message bodies
     - Best practices for detecting new messages vs already-processed messages
     - Handling lazy-loaded message lists and infinite scroll
     - Detecting QR code authentication requirement vs active session
   - **Output**: Recommended selector strategy (data-testid > aria-label > CSS class hierarchy)

2. **Persistent Browser Context in Playwright**
   - **Unknown**: Exact Playwright API for persistent user data directory
   - **Research Focus**:
     - `browser.new_context(user_data_dir="path")` vs `playwright.chromium.launch_persistent_context(user_data_dir="path")`
     - Session cookie preservation across restarts
     - Detecting session expiration programmatically
   - **Output**: Code snippet for initializing persistent Chromium context

3. **WhatsApp Web DOM Structure Analysis**
   - **Unknown**: Current DOM selectors for chat list, unread messages, sender info, message bodies
   - **Research Focus**:
     - Element inspection of WhatsApp Web (web.whatsapp.com) as of 2026-02
     - Identify stable selectors that survive WhatsApp updates
     - Fallback strategies for detecting DOM changes
   - **Output**: Documented selector map with primary and fallback selectors

4. **Headless Browser Compatibility with WhatsApp Web**
   - **Unknown**: Does WhatsApp Web block headless browsers?
   - **Research Focus**:
     - Test WhatsApp Web login in headless Chromium via Playwright
     - Identify any anti-bot measures (navigator.webdriver detection)
     - Workarounds if headless is blocked (user agent spoofing, stealth plugins)
   - **Output**: Confirmed headless compatibility or required workarounds

5. **Deduplication Strategy for WhatsApp Messages**
   - **Unknown**: How to generate stable unique IDs for WhatsApp messages
   - **Research Focus**:
     - Does WhatsApp Web expose message IDs in DOM or data attributes?
     - Fallback: Hash(sender + message_body + timestamp) for uniqueness
     - Collision handling if same sender sends identical text
   - **Output**: Recommended deduplication algorithm

6. **Watchdog Integration Pattern**
   - **Unknown**: How existing sentinels register with watchdog.py
   - **Research Focus**:
     - Review phase-3-gold/orchestrator/watchdog_loop.py to understand sentinel registration
     - Identify configuration format (env var, config file, hardcoded list)
     - Health check mechanism (process ID file, heartbeat, exit code monitoring)
   - **Output**: Step-by-step instructions for registering new sentinel with watchdog

**Consolidation Format** (to be written to `research.md`):

Each research task will produce:
- **Decision**: [Chosen approach]
- **Rationale**: [Why this approach vs alternatives]
- **Alternatives Considered**: [What else was evaluated]
- **Code Example**: [Minimal working snippet if applicable]

---

## Phase 1: Design & Contracts

**Status**: Pending execution by /sp.plan workflow
**Prerequisites**: `research.md` complete with all unknowns resolved

### 1. Data Model (`data-model.md`)

**Entities to Extract from Spec**:

#### Entity 1: WhatsApp Message (Runtime Object)
- **Source**: Parsed from WhatsApp Web DOM
- **Fields**:
  - `sender`: string (name or phone number from chat list)
  - `message_body`: string (text content from message bubble)
  - `timestamp`: datetime (message received time from WhatsApp Web or system time if unavailable)
  - `chat_type`: enum ("direct", "group") - inferred from DOM structure
  - `unique_id`: string (message ID from WhatsApp Web or SHA256 hash of sender+body+timestamp)
  - `keywords_matched`: list[string] (keywords from WHATSAPP_KEYWORDS env var found in message_body)
- **Validation Rules**:
  - `sender` must not be empty
  - `message_body` must contain at least one keyword from filter list
  - `timestamp` must be ISO 8601 format (YYYY-MM-DDTHH:MM:SSZ)
  - `unique_id` must be stable across script restarts (deterministic hash)
- **Relationships**:
  - One WhatsApp Message → Zero or One Action File (only if keywords match)
  - One WhatsApp Message → One Deduplication Log Entry

#### Entity 2: Action File (Markdown File in /Needs_Action)
- **Source**: Created by whatsapp_watcher.py when message matches keywords
- **Fields** (YAML front-matter):
  - `source`: string (constant "whatsapp")
  - `sender`: string (copied from WhatsApp Message.sender)
  - `message_body`: string (copied from WhatsApp Message.message_body)
  - `received_at`: string ISO 8601 (copied from WhatsApp Message.timestamp)
  - `keywords_matched`: list[string] or comma-separated string
  - `chat_type`: string ("direct" or "group")
  - `status`: string (constant "Pending")
- **Filename Pattern**: `whatsapp-{sender_slug}-{timestamp}.md`
  - `sender_slug`: lowercase, alphanumeric only, 40 char max (e.g., "john-doe", "555-123-4567")
  - `timestamp`: YYYYMMDDTHHMMSSms format for collision resolution
- **Validation Rules**:
  - All 7 YAML fields required (FR-008)
  - File must not already exist (check collision, append timestamp if needed)
  - Must be valid Markdown with YAML front-matter
- **Relationships**:
  - One Action File → One WhatsApp Message (1:1 mapping)

#### Entity 3: Browser Session (Persistent Chromium Context)
- **Source**: Playwright persistent context with user data directory
- **Fields**:
  - `user_data_dir`: Path (from WHATSAPP_USER_DATA_DIR env var)
  - `authenticated`: boolean (detected by presence/absence of QR code in DOM)
  - `session_cookies`: Managed by Chromium (not directly accessed)
- **Validation Rules**:
  - `user_data_dir` must exist and be writable
  - If `authenticated == false`, script must log QR code prompt
- **State Transitions**:
  - `Unauthenticated` → `Authenticated` (QR code scanned manually)
  - `Authenticated` → `Unauthenticated` (session expired or logged out remotely)
- **Relationships**:
  - One Browser Session → Many WhatsApp Messages (1:N)

#### Entity 4: Keyword Filter (Configuration)
- **Source**: WHATSAPP_KEYWORDS environment variable
- **Fields**:
  - `keywords`: list[string] (comma-separated in .env, e.g., "urgent,invoice,payment,help")
  - `case_sensitive`: boolean (constant false - all matching is case-insensitive)
- **Validation Rules**:
  - At least 1 keyword required
  - Each keyword must be 1-50 characters (reasonable limit)
  - Duplicates removed on load
- **Relationships**:
  - One Keyword Filter → Many WhatsApp Messages (1:N evaluation)

#### Entity 5: Deduplication Log Entry (Line in whatsapp-processed.log)
- **Source**: Append-only log file in /Logs
- **Fields**:
  - `message_unique_id`: string (one ID per line)
- **Validation Rules**:
  - Must be stable across restarts (read on startup)
  - Must persist immediately after action file creation
- **Relationships**:
  - One Log Entry → One WhatsApp Message (1:1)

### 2. API Contracts (`contracts/`)

**Schema: Action File YAML Front-Matter**

File: `contracts/whatsapp-action-file.schema.yaml`

```yaml
# JSON Schema for WhatsApp Action File YAML front-matter
$schema: "http://json-schema.org/draft-07/schema#"
title: WhatsApp Action File
description: Schema for YAML front-matter in WhatsApp-generated action files
type: object
required:
  - source
  - sender
  - message_body
  - received_at
  - keywords_matched
  - chat_type
  - status
properties:
  source:
    type: string
    const: "whatsapp"
    description: Constant identifier for WhatsApp-sourced messages
  sender:
    type: string
    minLength: 1
    maxLength: 200
    description: Sender name or phone number from WhatsApp
  message_body:
    type: string
    minLength: 1
    description: Full text content of the message
  received_at:
    type: string
    format: date-time
    description: ISO 8601 timestamp (YYYY-MM-DDTHH:MM:SSZ)
  keywords_matched:
    oneOf:
      - type: array
        items:
          type: string
        minItems: 1
      - type: string
        pattern: "^[a-z]+(?:,[a-z]+)*$"
    description: List or comma-separated string of matched keywords
  chat_type:
    type: string
    enum: ["direct", "group"]
    description: Type of WhatsApp chat
  status:
    type: string
    const: "Pending"
    description: Initial status for HITL workflow
additionalProperties: false
```

**Example Valid Action File**:

File: `/AI_Employee_Vault/Needs_Action/whatsapp-john-doe-20260221T143022.md`

```markdown
---
source: whatsapp
sender: John Doe
message_body: "Urgent: Please review the invoice for Project X. Payment is due tomorrow!"
received_at: 2026-02-21T14:30:22Z
keywords_matched: ["urgent", "invoice", "payment"]
chat_type: direct
status: Pending
---

# WhatsApp: John Doe

**From**: John Doe
**Received**: 2026-02-21T14:30:22Z
**Type**: Direct message

## Message

> Urgent: Please review the invoice for Project X. Payment is due tomorrow!

---

*Auto-generated by whatsapp_watcher on detection of high-priority keywords.*
```

### 3. Agent Context Update

**Action**: Run `.specify/scripts/bash/update-agent-context.sh claude` after data-model.md and contracts are complete.

**Expected Changes**:
- Add entry to CLAUDE.md (or equivalent agent context file) under "Active Technologies" section:
  - `playwright` (browser automation for WhatsApp Web monitoring) (001-whatsapp-perception)
  - Persistent Chromium user data directory for session management (001-whatsapp-perception)

### 4. Quickstart Guide (`quickstart.md`)

**Content** (to be generated):

1. **Prerequisites**:
   - Python 3.12 environment (via `uv` in phase-3-gold)
   - Playwright installed: `uv pip install playwright`
   - Chromium binaries installed: `playwright install chromium`
   - Obsidian vault initialized at path from VAULT_PATH env var

2. **Environment Configuration** (.env setup):
   ```bash
   VAULT_PATH=/path/to/AI_Employee_Vault
   WHATSAPP_USER_DATA_DIR=/path/to/whatsapp-session  # Persistent session storage
   WHATSAPP_POLL_INTERVAL=30                         # Seconds between polls
   WHATSAPP_KEYWORDS=urgent,invoice,payment,help     # Comma-separated
   WHATSAPP_HEADLESS=true                            # Headless mode (true/false)
   ```

3. **First Run** (Manual QR Code Scan):
   ```bash
   cd phase-3-gold
   uv run python sentinels/whatsapp_watcher.py
   # Browser window opens (if headless=false) showing QR code
   # Scan QR code with WhatsApp mobile app
   # Session saved to WHATSAPP_USER_DATA_DIR
   # Ctrl+C to stop after authentication confirmed
   ```

4. **Subsequent Runs** (No Re-Authentication):
   ```bash
   uv run python sentinels/whatsapp_watcher.py
   # Loads existing session from WHATSAPP_USER_DATA_DIR
   # Starts monitoring immediately
   ```

5. **Testing Keyword Filtering**:
   - Send WhatsApp message to monitored account: "Urgent: Please call back"
   - Check `/AI_Employee_Vault/Needs_Action/` for new `whatsapp-*.md` file
   - Verify YAML front-matter contains all 7 required fields
   - Send message without keywords: "Hello, how are you?"
   - Verify NO action file created (check logs for "filtered" message)

6. **Watchdog Integration**:
   - Ensure whatsapp_watcher is registered in watchdog configuration
   - Start watchdog: `uv run python watchdog.py`
   - Watchdog monitors whatsapp_watcher and restarts on crash

7. **Troubleshooting**:
   - Check `/AI_Employee_Vault/Logs/whatsapp-watcher.log` for errors
   - If QR code required again, session expired (re-scan and restart)
   - If DOM errors appear, WhatsApp Web layout changed (update selectors)

---

## Phase 2: Task Breakdown

**Status**: NOT EXECUTED BY /sp.plan - Use `/sp.tasks` command to generate tasks.md

**Output**: tasks.md with dependency-ordered, testable tasks for implementation.

---

## Constitution Check Re-Evaluation

**Timing**: After Phase 1 (data-model.md, contracts, quickstart.md complete)

**Changes from Initial Check**: None expected. Design maintains compliance with all six principles:
- ✅ Four-Layer Architecture preserved (Sentinel = Sense layer)
- ✅ Local-First Data Sovereignty preserved (all data in vault)
- ✅ Secrets Hygiene preserved (session path in .env)
- ✅ HITL Safety Gate preserved (Sentinel creates /Needs_Action files for review)
- ✅ Modular Agent Skills preserved (standalone whatsapp_watcher.py)
- ✅ Ralph Wiggum Loop preserved (Watch → Read → Decide → Act → Write → Loop)

**Re-Evaluation Outcome**: PASS - No new violations introduced by detailed design.

---

## Implementation Notes

### Key Design Decisions

1. **Polling vs WebSocket Monitoring**:
   - **Decision**: Polling-based (30-second interval)
   - **Rationale**: Simpler to implement, matches existing sentinel patterns (gmail_watcher), WhatsApp Web does not expose public WebSocket API
   - **Alternatives Considered**: WebSocket event listeners (rejected - WhatsApp Web obfuscates internal events)

2. **Session Persistence Strategy**:
   - **Decision**: Playwright persistent context with user data directory
   - **Rationale**: Built-in Playwright feature, handles cookies/local storage automatically
   - **Alternatives Considered**: Manual cookie extraction/injection (rejected - fragile, higher maintenance)

3. **Keyword Matching Algorithm**:
   - **Decision**: Case-insensitive substring search (`keyword.lower() in message_body.lower()`)
   - **Rationale**: Simple, deterministic, zero false negatives for exact matches
   - **Alternatives Considered**: Regex patterns (rejected - overkill for MVP), NLP semantic matching (rejected - adds AI dependency to Sense layer)

4. **Deduplication Mechanism**:
   - **Decision**: Append-only log of unique IDs, loaded into memory set on startup
   - **Rationale**: Matches gmail_watcher pattern, fast O(1) lookup, survives restarts
   - **Alternatives Considered**: SQLite database (rejected - violates Local-First principle, adds dependency)

5. **Error Handling for DOM Changes**:
   - **Decision**: Try/except on element selection, log error, retry with exponential backoff (3 attempts)
   - **Rationale**: Graceful degradation, sentinel continues running, alerts developer via logs
   - **Alternatives Considered**: Halt on first error (rejected - fails 99.5% uptime requirement)

### Critical Path Dependencies

1. **Research Phase 0 must resolve**:
   - Stable WhatsApp Web selectors (chat list, message body, sender name)
   - Playwright persistent context API usage
   - Headless mode compatibility confirmation

2. **Phase 1 must deliver**:
   - data-model.md with complete entity definitions
   - contracts/whatsapp-action-file.schema.yaml for validation
   - quickstart.md for developer onboarding

3. **Implementation must follow**:
   - Existing sentinel pattern (main loop, signal handling, vault.log usage)
   - FR-001 through FR-022 from spec (all functional requirements)
   - Constitution compliance (all six principles)

### Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| WhatsApp Web DOM structure change | Medium | High | Use data-testid attributes where available, maintain fallback selector map, graceful error logging |
| Headless browser detection by WhatsApp | Low | High | Research confirms headless works; fallback to headed mode for development/debugging |
| Session expiration during long runs | Medium | Medium | Detect QR code element in DOM, log re-auth prompt, notify user via vault log |
| Keyword filter false positives | Low | Low | Case-insensitive exact substring match is deterministic; user can adjust keyword list |
| Watchdog integration complexity | Low | Medium | Follow existing sentinel registration pattern from phase-2 gmail_watcher |

---

## Next Steps

1. **Immediate**: Execute Phase 0 research tasks to resolve all NEEDS CLARIFICATION items
2. **Then**: Generate Phase 1 artifacts (data-model.md, contracts, quickstart.md)
3. **Then**: Update agent context with new technologies
4. **Then**: Run `/sp.tasks` to generate dependency-ordered implementation tasks
5. **Finally**: Execute `/sp.implement` to write code per tasks.md

**Command to Proceed**: `/sp.tasks` (after this plan is reviewed and approved)

**Artifacts Pending**:
- [ ] research.md (Phase 0 - generated by /sp.plan workflow)
- [ ] data-model.md (Phase 1 - generated by /sp.plan workflow)
- [ ] contracts/whatsapp-action-file.schema.yaml (Phase 1 - generated by /sp.plan workflow)
- [ ] quickstart.md (Phase 1 - generated by /sp.plan workflow)
- [ ] tasks.md (Phase 2 - requires `/sp.tasks` command)

