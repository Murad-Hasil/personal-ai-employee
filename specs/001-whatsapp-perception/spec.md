# Feature Specification: WhatsApp Perception Layer (Gold Tier)

**Feature Branch**: `001-whatsapp-perception`
**Created**: 2026-02-21
**Status**: Draft
**Input**: User description: "Create the technical specification for the WhatsApp Perception Layer (Gold Tier).

SCOPE:
1. Technology: Implement a Playwright-based Python Sentinel script ('whatsapp_watcher.py') as described on Page 8 of the blueprint.
2. Persistence: Configure persistent browser context (User Data Dir) so the AI stays logged into WhatsApp Web without re-scanning QR codes.
3. Intelligence: Implement keyword-based filtering. The script must only create .md files in /Needs_Action for messages containing high-value keywords like "urgent", "invoice", "payment", or "help".
4. Metadata: Generated files in /Needs_Action must include the sender's name/number, message body, and a timestamp in the YAML front-matter.
5. Integration: Ensure the script is compatible with the Phase 3 'watchdog.py' for auto-restart capabilities.

CONSTRAINTS:
- Must use 'playwright' in headless mode for background operation.
- Secrets (Session paths) must be stored in the .env file.
- All code must reside in the '/phase-3-gold/sentinels' directory."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Persistent WhatsApp Session Management (Priority: P1)

As a business owner, I need the system to maintain a persistent WhatsApp Web session so that I don't have to manually re-authenticate with QR codes after every restart or system reboot.

**Why this priority**: Without session persistence, the system cannot operate autonomously and requires manual intervention for every restart. This is the foundational capability that enables all other features.

**Independent Test**: Can be fully tested by starting the watcher script, confirming WhatsApp Web login via QR code scan once, stopping the script, and restarting it to verify that no re-authentication is required. Delivers value by eliminating manual authentication overhead.

**Acceptance Scenarios**:

1. **Given** the watcher script runs for the first time with no saved session, **When** the script launches WhatsApp Web, **Then** the system displays a QR code for manual scanning and saves the authenticated session to a persistent user data directory.

2. **Given** a previously authenticated session exists in the user data directory, **When** the watcher script restarts, **Then** WhatsApp Web loads without requiring QR code re-authentication.

3. **Given** the WhatsApp Web session expires or is logged out remotely, **When** the watcher detects the session is invalid, **Then** the system logs an error and prompts for re-authentication via QR code.

---

### User Story 2 - Intelligent Message Filtering and Action Creation (Priority: P2)

As a business owner, I need the system to monitor incoming WhatsApp messages and automatically surface only high-priority messages (containing keywords like "urgent", "invoice", "payment", or "help") as actionable items in my Obsidian vault's Needs_Action folder.

**Why this priority**: This delivers the core intelligence layer that separates signal from noise, ensuring the business owner only reviews messages requiring immediate attention. Without P1 (session persistence), this capability cannot function.

**Independent Test**: Can be fully tested by sending WhatsApp messages with and without target keywords to the monitored account, then verifying that only keyword-matching messages appear as .md files in /Needs_Action. Delivers value by reducing manual triage workload.

**Acceptance Scenarios**:

1. **Given** the watcher script is monitoring WhatsApp Web, **When** a new message arrives containing the keyword "urgent", **Then** the system creates a .md file in /AI_Employee_Vault/Needs_Action with the sender, message body, and timestamp in YAML front-matter.

2. **Given** the watcher script is monitoring WhatsApp Web, **When** a new message arrives without any target keywords, **Then** the system does NOT create a .md file and logs the message as filtered.

3. **Given** a message contains multiple keywords (e.g., "urgent invoice payment"), **When** the watcher processes it, **Then** the system creates exactly one .md file with all matching keywords recorded in the front-matter metadata.

4. **Given** a message from the same sender is already processed, **When** a duplicate message arrives with the same content and timestamp, **Then** the system skips creation and logs it as a duplicate.

---

### User Story 3 - Headless Background Operation (Priority: P3)

As a business owner, I need the WhatsApp watcher to run in headless mode as a background process so that it does not interfere with my desktop environment or require a visible browser window.

**Why this priority**: This enables true autonomous operation and system stability. While important for production deployment, the watcher can still function in headed mode for development and testing. Depends on P1 and P2 being operational.

**Independent Test**: Can be fully tested by launching the script with headless mode enabled and verifying via process monitoring that no browser window is displayed while messages are still processed correctly. Delivers value by enabling 24/7 unattended operation.

**Acceptance Scenarios**:

1. **Given** the watcher script is configured for headless mode, **When** the script starts, **Then** no visible browser window appears and the process runs silently in the background.

2. **Given** the watcher is running in headless mode, **When** a high-priority message arrives, **Then** the system still creates the corresponding .md file in /Needs_Action without requiring a visible UI.

3. **Given** an error occurs in headless mode (e.g., WhatsApp Web layout change), **When** the error is detected, **Then** the system logs the error to /Logs/whatsapp-watcher.log and continues running without crashing.

---

### User Story 4 - Watchdog Integration for Auto-Restart (Priority: P4)

As a business owner, I need the WhatsApp watcher to integrate with the Phase 3 watchdog.py process manager so that it automatically restarts if it crashes or stops unexpectedly.

**Why this priority**: This ensures system reliability and uptime. While critical for production, it depends on all prior priorities being stable and functional.

**Independent Test**: Can be fully tested by manually terminating the watcher process and verifying that watchdog.py detects the termination and restarts the script within the configured timeout. Delivers value by ensuring 24/7 availability without manual intervention.

**Acceptance Scenarios**:

1. **Given** the watcher script is managed by watchdog.py, **When** the watcher process terminates unexpectedly, **Then** watchdog.py detects the termination within 30 seconds and restarts the watcher.

2. **Given** the watcher script crashes with an unhandled exception, **When** the crash occurs, **Then** the error is logged to /Logs/whatsapp-watcher.log and watchdog.py initiates a restart.

3. **Given** the watcher script is running under watchdog.py management, **When** a SIGTERM signal is sent to gracefully stop the watcher, **Then** the watcher shuts down cleanly and logs the shutdown event before exiting.

---

### Edge Cases

- **What happens when WhatsApp Web's DOM structure changes after an update?**
  The watcher should fail gracefully, log the parsing error with details about the failed element selector, and continue attempting to monitor. The system should not crash or require manual intervention.

- **How does the system handle messages arriving in rapid succession (< 1 second apart)?**
  The watcher should process each message individually without dropping any. If the processing queue backs up, messages should be queued and processed sequentially with deduplication applied.

- **What happens when the /Needs_Action folder reaches storage limits or file count limits?**
  The watcher should detect write failures, log an error with details, and continue monitoring. The system should not crash and should surface the storage issue in /Logs for manual remediation.

- **How does the system handle group chat messages versus direct messages?**
  The watcher should process both types identically if they contain target keywords. Group messages should include the group name and sender's name in the metadata to distinguish them from direct messages.

- **What happens when the network connection drops during monitoring?**
  The watcher should detect network failures, log reconnection attempts, and re-establish the WhatsApp Web session once connectivity is restored. Session persistence should prevent re-authentication.

- **How does the system handle messages with attachments (images, PDFs, voice notes)?**
  The watcher should extract the message text content for keyword matching. Attachments should be noted in the metadata (attachment type and count) but not downloaded or stored in the initial implementation.

- **What happens when multiple keywords match the same message?**
  The watcher should create one .md file and record all matching keywords in the YAML front-matter as a list or comma-separated string.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST use Playwright library to control WhatsApp Web in a headless Chromium browser instance.

- **FR-002**: System MUST configure a persistent browser context using a user data directory path loaded from the WHATSAPP_USER_DATA_DIR environment variable in .env.

- **FR-003**: System MUST detect when WhatsApp Web requires QR code authentication and log a prompt for manual scanning on first run or when the session expires.

- **FR-004**: System MUST poll WhatsApp Web for new unread messages at an interval defined by WHATSAPP_POLL_INTERVAL environment variable (default: 30 seconds).

- **FR-005**: System MUST filter messages based on a configurable keyword list loaded from WHATSAPP_KEYWORDS environment variable (default: "urgent,invoice,payment,help").

- **FR-006**: System MUST perform case-insensitive keyword matching against message body text.

- **FR-007**: System MUST create a Markdown file in /AI_Employee_Vault/Needs_Action for each message matching at least one keyword.

- **FR-008**: System MUST include YAML front-matter in each generated .md file with the following fields:
  - `source`: "whatsapp"
  - `sender`: sender's name or phone number
  - `message_body`: full message text
  - `received_at`: ISO 8601 timestamp (YYYY-MM-DDTHH:MM:SSZ)
  - `keywords_matched`: list of matched keywords
  - `chat_type`: "direct" or "group"
  - `status`: "Pending"

- **FR-009**: System MUST generate unique filenames for each action file using the pattern: `whatsapp-{sender_slug}-{timestamp}.md` where sender_slug is a sanitized version of the sender name/number.

- **FR-010**: System MUST handle filename collisions by appending a millisecond-precision timestamp if a file with the same name already exists.

- **FR-011**: System MUST maintain a deduplication log at /AI_Employee_Vault/Logs/whatsapp-processed.log containing unique identifiers (message ID or hash) of already-processed messages.

- **FR-012**: System MUST skip creating .md files for messages already recorded in the deduplication log.

- **FR-013**: System MUST append each processed message's unique identifier to the deduplication log immediately after creating the .md file.

- **FR-014**: System MUST log all significant events (startup, shutdown, message processing, errors) to /AI_Employee_Vault/Logs/whatsapp-watcher.log using the structured format: `[TIMESTAMP] [LEVEL] script_name | STEP: step_name | FILE: filename | MSG: message`.

- **FR-015**: System MUST run in headless mode by default when WHATSAPP_HEADLESS environment variable is set to "true".

- **FR-016**: System MUST provide a non-headless mode for debugging when WHATSAPP_HEADLESS is set to "false".

- **FR-017**: System MUST handle SIGTERM signals gracefully by closing the browser instance, flushing logs, and exiting cleanly.

- **FR-018**: System MUST handle KeyboardInterrupt (Ctrl+C) gracefully by closing the browser instance, flushing logs, and printing a clean shutdown message.

- **FR-019**: System MUST use the vault.py utility from phase-3-gold/orchestrator for writing logs to ensure consistency with other sentinels.

- **FR-020**: System MUST retry transient DOM errors (element not found, stale element) up to 3 times with exponential backoff before logging a critical error.

- **FR-021**: System MUST continue running without crashing if WhatsApp Web DOM structure changes, logging parsing errors and attempting to reconnect.

- **FR-022**: System MUST load environment variables from the .env file located at the phase-3-gold parent directory.

### Key Entities *(include if feature involves data)*

- **WhatsApp Message**: Represents an incoming message from WhatsApp Web.
  - Attributes: sender name/number, message body text, timestamp, chat type (direct/group), unique message ID
  - Relationships: One message can match multiple keywords; one message creates at most one action file

- **Action File**: Represents a Markdown file created in /Needs_Action for a high-priority message.
  - Attributes: YAML front-matter (source, sender, message_body, received_at, keywords_matched, chat_type, status), filename, file path
  - Relationships: One action file corresponds to one WhatsApp message; multiple action files can exist for the same sender

- **Browser Session**: Represents the authenticated WhatsApp Web session stored in the persistent user data directory.
  - Attributes: user data directory path, authentication state (authenticated/expired), session cookies
  - Relationships: One session persists across multiple watcher restarts

- **Keyword Filter**: Represents the configurable list of keywords used for message filtering.
  - Attributes: keyword list (comma-separated string from .env), case-insensitive matching rules
  - Relationships: One keyword can match multiple messages; one message can match multiple keywords

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: System successfully maintains a WhatsApp Web session for at least 7 consecutive days without requiring re-authentication, measured by zero QR code prompts after initial setup.

- **SC-002**: System processes incoming WhatsApp messages and creates action files in /Needs_Action within 60 seconds of message arrival, measured by timestamp comparison.

- **SC-003**: System achieves 100% accuracy in keyword detection with zero false negatives (missed keyword matches) and zero false positives (non-matching messages creating action files), validated through test message batches.

- **SC-004**: System runs continuously in headless mode for at least 24 hours without crashing or requiring manual intervention, measured by process uptime monitoring.

- **SC-005**: System creates correctly formatted .md files with complete YAML front-matter (all 7 required fields populated) for 100% of processed messages, validated by automated schema checks.

- **SC-006**: System successfully deduplicates messages with 100% accuracy, ensuring no message creates multiple action files even when received multiple times or processed after restart.

- **SC-007**: System integrates seamlessly with watchdog.py and automatically recovers from crashes within 30 seconds, measured by restart latency after simulated termination.

- **SC-008**: System reduces manual WhatsApp message triage time by at least 80%, measured by comparing time spent reviewing all messages versus reviewing only filtered action files.

## Assumptions

- WhatsApp Web's DOM structure remains relatively stable or changes are infrequent. If breaking changes occur, the system logs errors and requires a code update to adjust selectors.

- The business owner has a stable internet connection during WhatsApp Web monitoring. Brief network interruptions are tolerated, but prolonged outages require manual intervention.

- The target keyword list remains relatively small (< 20 keywords) to ensure efficient case-insensitive matching without performance degradation.

- The /AI_Employee_Vault/Needs_Action folder has sufficient storage capacity for at least 1000 action files before manual archival or cleanup is required.

- The business owner scans the WhatsApp Web QR code manually during initial setup or when session re-authentication is needed (logged as a prompt).

- Playwright browser automation is compatible with the system's operating environment (Linux, macOS, or Windows WSL2).

- Message unique identifiers (message IDs or content hashes) are stable and can be reliably used for deduplication across restarts.

- The business owner configures the .env file with correct paths and credentials before running the watcher for the first time.

## Non-Functional Requirements

### Performance

- The watcher MUST process and filter a batch of up to 50 new messages within 5 seconds to prevent backlog buildup during high-traffic periods.

- The watcher MUST poll WhatsApp Web at the configured interval (default 30 seconds) with no more than ±5 seconds of drift.

- Headless browser startup MUST complete within 15 seconds on a system with 2GB available RAM.

### Reliability

- The watcher MUST achieve 99.5% uptime over a 30-day period when managed by watchdog.py, excluding planned maintenance.

- The watcher MUST handle transient DOM errors without crashing at least 95% of the time, retrying up to 3 times before logging a critical error.

- The watcher MUST gracefully handle SIGTERM and KeyboardInterrupt signals 100% of the time without data loss or corrupted log files.

### Security

- The watcher MUST store the WhatsApp session data (user data directory) in a path defined by the WHATSAPP_USER_DATA_DIR environment variable, never hardcoded or committed to version control.

- The watcher MUST NOT log message content or sender details to stdout, only to the structured log file in /Logs.

- The .env file containing WHATSAPP_USER_DATA_DIR MUST be listed in .gitignore to prevent accidental commit of session paths.

### Maintainability

- The watcher script MUST follow the architectural pattern established by existing sentinels (file_system_sentinel.py, gmail_watcher_sentinel.py) to ensure consistency and ease of onboarding.

- The watcher script MUST include a module-level docstring explaining its purpose, dependencies, and how to run/stop it.

- The watcher script MUST use the shared vault.py logging utility instead of custom logging implementations.

## Dependencies

- **External Libraries**: `playwright` (browser automation), `python-dotenv` (environment variable loading), `watchdog` (optional for file system monitoring utilities if reused)

- **System Requirements**: Chromium browser binaries installed via Playwright (`playwright install chromium`)

- **Phase 3 Shared Modules**: `orchestrator.vault.Vault` (logging and vault path utilities)

- **Environment Configuration**: `.env` file at project root with required variables (VAULT_PATH, WHATSAPP_USER_DATA_DIR, WHATSAPP_POLL_INTERVAL, WHATSAPP_KEYWORDS, WHATSAPP_HEADLESS)

- **Watchdog Integration**: `phase-3-gold/watchdog.py` must be configured to monitor and restart the whatsapp_watcher.py process

- **Obsidian Vault Structure**: /AI_Employee_Vault must exist with /Needs_Action and /Logs subdirectories

## Open Questions

None. All requirements are specified with reasonable defaults and assumptions documented.
