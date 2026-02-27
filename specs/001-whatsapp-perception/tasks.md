# Implementation Tasks: WhatsApp Perception Layer (Gold Tier)

**Feature**: 001-whatsapp-perception
**Branch**: `001-whatsapp-perception`
**Date**: 2026-02-21
**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

## Overview

This task list implements the WhatsApp Perception Layer following the Spec-Driven Development workflow. Tasks are organized by user story to enable independent implementation and testing per MVP principles.

**Tech Stack**: Python 3.12, Playwright (browser automation), python-dotenv, frontmatter (YAML)
**Target**: phase-3-gold/sentinels/whatsapp_watcher.py
**Testing**: Manual acceptance testing per spec scenarios (no automated tests)

## Task Format

```
- [ ] [TaskID] [P?] [Story?] Description with file path
```

- **[P]**: Parallelizable task (different files, no blocking dependencies)
- **[Story]**: User story label ([US1], [US2], [US3], [US4])
- **TaskID**: Sequential execution order (T001, T002, T003...)

---

## Phase 1: Setup & Environment Configuration

**Goal**: Initialize development environment and verify prerequisites

### Environment Setup

- [ ] T001 Install Playwright library in phase-3-gold virtual environment via `uv pip install playwright`
- [ ] T002 Install Chromium browser binaries via `playwright install chromium` in WSL environment
- [ ] T003 Verify Chromium installation by running `playwright --version` and checking for chromium in output
- [ ] T004 Create `.env.example` template in phase-3-gold/ with WhatsApp-specific variables (WHATSAPP_USER_DATA_DIR, WHATSAPP_POLL_INTERVAL, WHATSAPP_KEYWORDS, WHATSAPP_HEADLESS)
- [ ] T005 [P] Update phase-3-gold/.gitignore to ensure .env and whatsapp-session/ directories are excluded
- [ ] T006 [P] Create directory structure for WhatsApp session storage: `mkdir -p whatsapp-session` in phase-3-gold/

### Vault Preparation

- [ ] T007 Verify /AI_Employee_Vault/Needs_Action directory exists and is writable
- [ ] T008 Verify /AI_Employee_Vault/Logs directory exists and is writable
- [ ] T009 Create whatsapp-processed.log file in /AI_Employee_Vault/Logs for deduplication tracking

---

## Phase 2: Foundational Infrastructure

**Goal**: Shared utilities and base configuration required by all user stories

### Vault Logging Utility

- [ ] T010 Review phase-3-gold/orchestrator/vault.py to check if `.log()` method exists
- [ ] T011 If missing: Add `.log(script, step, file, msg, level="INFO")` method to Vault class in phase-3-gold/orchestrator/vault.py following Phase 2 implementation pattern (timestamp, log routing to watcher.log vs loop.log)
- [ ] T012 Test vault.log() by running `uv run python -c "from orchestrator.vault import Vault; v=Vault(); v.log('test', 'init', 'none', 'test message')"` and verifying output in /AI_Employee_Vault/Logs/watcher.log

### Configuration Management

- [ ] T013 Create helper function `load_env_vars()` to parse and validate required environment variables (VAULT_PATH, WHATSAPP_USER_DATA_DIR, WHATSAPP_POLL_INTERVAL, WHATSAPP_KEYWORDS, WHATSAPP_HEADLESS) with sensible defaults

---

## Phase 3: User Story 1 - Persistent WhatsApp Session Management (P1)

**Story Goal**: Maintain persistent WhatsApp Web session without QR code re-authentication after restarts

**Independent Test**: Start watcher → scan QR code → stop watcher → restart watcher → verify no QR code required

**Priority**: P1 (Foundational - blocks all other stories)

### Session Initialization Script

- [ ] T014 [US1] Create phase-3-gold/sentinels/whatsapp_session_init.py script for one-time QR code authentication
- [ ] T015 [US1] Implement Playwright persistent context initialization using `launch_persistent_context(user_data_dir)` with headless=False in whatsapp_session_init.py
- [ ] T016 [US1] Add WhatsApp Web navigation logic (`page.goto("https://web.whatsapp.com")`) with `wait_for_load_state("networkidle")` in session init script
- [ ] T017 [US1] Implement QR code detection using `page.query_selector("canvas[aria-label*='QR']")` and display user prompt to scan with mobile app
- [ ] T018 [US1] Add authentication success detection by waiting for chat list element `page.wait_for_selector('div[aria-label="Chat list"]', timeout=60000)`
- [ ] T019 [US1] Add graceful shutdown logic (context.close(), playwright.stop()) after successful authentication confirmation

### Persistent Session in Main Watcher

- [ ] T020 [US1] Create phase-3-gold/sentinels/whatsapp_watcher.py with module-level docstring explaining purpose, dependencies, run/stop commands
- [ ] T021 [US1] Implement environment variable loading using dotenv in whatsapp_watcher.py main() function
- [ ] T022 [US1] Implement persistent context launch with headless mode controlled by WHATSAPP_HEADLESS env var in whatsapp_watcher.py
- [ ] T023 [US1] Add Chromium launch args `["--disable-blink-features=AutomationControlled", "--no-sandbox", "--disable-dev-shm-usage"]` to avoid bot detection
- [ ] T024 [US1] Implement WhatsApp Web navigation and initial page load logic in whatsapp_watcher.py
- [ ] T025 [US1] Add session validation check: detect QR code presence → log error → wait for manual re-auth if session expired
- [ ] T026 [US1] Implement vault logging for session init events (authenticated, session loaded, session expired) using vault.log()

### Acceptance Testing (US1)

- [ ] T027 [US1] Test first-run authentication: Run session init script, scan QR code, verify session saved to WHATSAPP_USER_DATA_DIR
- [ ] T028 [US1] Test session persistence: Stop watcher, restart watcher, verify chat list loads without QR code
- [ ] T029 [US1] Test session expiration handling: Manually logout from WhatsApp Web on mobile, restart watcher, verify QR code detection and error logging

---

## Phase 4: User Story 2 - Intelligent Message Filtering and Action Creation (P2)

**Story Goal**: Monitor WhatsApp messages and surface only keyword-matching messages as .md files in /Needs_Action

**Independent Test**: Send message with keyword "urgent" → verify .md file created; send message without keywords → verify no file created

**Priority**: P2 (Core value - depends on US1)

**Dependencies**: Requires US1 (session persistence) to be complete

### DOM Selector Implementation

- [ ] T030 [US2] Research and document current WhatsApp Web DOM selectors for chat list, message text, sender name in phase-3-gold/sentinels/whatsapp_watcher.py as comments
- [ ] T031 [US2] Implement fallback selector function `get_element_with_fallback(page, selectors_list, timeout)` using data-testid → aria-label → role → CSS hierarchy
- [ ] T032 [US2] Create selector map constants for CHAT_LIST_SELECTORS, MESSAGE_CONTAINER_SELECTORS, MESSAGE_TEXT_SELECTORS, SENDER_NAME_SELECTORS at module level

### Message Polling Loop

- [ ] T033 [US2] Implement main polling loop structure with configurable interval from WHATSAPP_POLL_INTERVAL env var
- [ ] T034 [US2] Add chat list scraping logic: locate unread chats using `div[aria-label*="unread"]` or equivalent fallback selector
- [ ] T035 [US2] Implement message extraction: for each unread chat, click to open, extract messages, parse sender and message body text
- [ ] T036 [US2] Add error handling for DOM element selection with retry logic (3 attempts, exponential backoff per research.md)
- [ ] T037 [US2] Implement graceful degradation: log DOM errors, continue monitoring, do not crash watcher on selector failures

### Keyword Filtering Logic

- [ ] T038 [US2] Load and parse WHATSAPP_KEYWORDS from env var into lowercase list (default: "urgent,invoice,payment,help")
- [ ] T039 [US2] Implement `matches_keywords(message_body, keywords)` function with case-insensitive substring search
- [ ] T040 [US2] Add multi-keyword matching: collect all matched keywords from message into list
- [ ] T041 [US2] Log filtered messages (non-matching) to vault.log() with "filtered" step for debugging

### Deduplication System

- [ ] T042 [US2] Implement `generate_message_id(sender, message_body)` using SHA256 hash of sender:body:timestamp_ms per research.md
- [ ] T043 [US2] Create `load_processed_ids(log_path)` function to read deduplication log into memory set on startup
- [ ] T044 [US2] Implement `mark_processed(log_path, message_id)` function to append message ID to whatsapp-processed.log
- [ ] T045 [US2] Add duplicate detection: check message_id in processed_ids set before creating action file

### Action File Creation

- [ ] T046 [US2] Implement `create_action_file(vault, sender, message_body, timestamp, keywords_matched, chat_type)` function
- [ ] T047 [US2] Generate unique filename using pattern `whatsapp-{sender_slug}-{timestamp}.md` with sender slugification (lowercase, alphanumeric, 40 char max)
- [ ] T048 [US2] Handle filename collisions by appending millisecond timestamp if file exists
- [ ] T049 [US2] Create YAML front-matter dict with 7 required fields: source="whatsapp", sender, message_body, received_at (ISO 8601), keywords_matched, chat_type ("direct" or "group"), status="Pending"
- [ ] T050 [US2] Generate Markdown body content with formatted message display (sender, timestamp, message preview)
- [ ] T051 [US2] Use vault.write_with_frontmatter() to write action file to /AI_Employee_Vault/Needs_Action/{filename}
- [ ] T052 [US2] Log action file creation to vault.log() with "found" step and filename

### Group vs Direct Chat Detection

- [ ] T053 [US2] Implement `detect_chat_type(chat_element)` function to distinguish direct vs group chats from DOM structure
- [ ] T054 [US2] For group chats: extract both group name and individual sender name for YAML metadata

### Acceptance Testing (US2)

- [ ] T055 [US2] Test keyword matching: Send WhatsApp message "Urgent: Please call" → verify action file created in /Needs_Action with keywords_matched=["urgent"]
- [ ] T056 [US2] Test non-matching: Send message "Hello, how are you?" → verify NO action file created, check logs for "filtered" entry
- [ ] T057 [US2] Test multi-keyword: Send message "Urgent invoice payment due" → verify one file created with keywords_matched=["urgent","invoice","payment"]
- [ ] T058 [US2] Test deduplication: Send same message twice → verify only one action file created, second logged as duplicate
- [ ] T059 [US2] Test group chat: Send keyword message in group → verify action file includes group name and sender in metadata

---

## Phase 5: User Story 3 - Headless Background Operation (P3)

**Story Goal**: Run watcher in headless mode without visible browser window for 24/7 operation

**Independent Test**: Set WHATSAPP_HEADLESS=true → start watcher → verify no browser window → send test message → verify file created

**Priority**: P3 (Production readiness - depends on US1 and US2)

**Dependencies**: Requires US1 (session) and US2 (message filtering) to be complete

### Headless Mode Implementation

- [ ] T060 [US3] Verify headless mode is controlled by WHATSAPP_HEADLESS env var in context launch (already implemented in T022)
- [ ] T061 [US3] Test headless browser launch: Set WHATSAPP_HEADLESS=true in .env, start watcher, verify no Chromium window appears in taskbar/process list
- [ ] T062 [US3] Verify all DOM operations work in headless mode (chat list access, message reading, element selection)

### Error Handling for Headless Mode

- [ ] T063 [US3] Add structured error logging for all exceptions in main loop with full traceback to /Logs/whatsapp-watcher.log
- [ ] T064 [US3] Implement error recovery: catch exceptions, log, sleep, continue polling (do not crash)
- [ ] T065 [US3] Add critical error detection: if same error repeats 10 times consecutively, log CRITICAL and exit cleanly for watchdog restart

### Acceptance Testing (US3)

- [ ] T066 [US3] Test headless operation: Run watcher with WHATSAPP_HEADLESS=true for 5 minutes, send test message, verify processing works without visible UI
- [ ] T067 [US3] Test error logging in headless: Introduce DOM error (invalid selector), verify error logged to whatsapp-watcher.log with traceback
- [ ] T068 [US3] Test continuous operation: Run watcher in headless mode for 1 hour, verify no crashes, check logs for stability

---

## Phase 6: User Story 4 - Watchdog Integration for Auto-Restart (P4)

**Story Goal**: Integrate watcher with watchdog.py for automatic crash recovery and 24/7 uptime

**Independent Test**: Start watchdog → kill watcher process → verify watchdog restarts watcher within 30 seconds

**Priority**: P4 (Reliability - depends on US1, US2, US3)

**Dependencies**: Requires US1, US2, US3 to be stable

### Signal Handling

- [ ] T069 [US4] Implement graceful shutdown handler for SIGTERM signal in whatsapp_watcher.py
- [ ] T070 [US4] Implement KeyboardInterrupt (Ctrl+C) handler for clean manual stop
- [ ] T071 [US4] Add cleanup logic in shutdown handlers: close browser context, stop Playwright, flush logs
- [ ] T072 [US4] Ensure shutdown handlers exit with code 0 (success) for watchdog compatibility
- [ ] T073 [US4] Test signal handling: Send SIGTERM to watcher process, verify clean shutdown logged and exit code 0

### Watchdog Registration

- [ ] T074 [US4] Review phase-3-gold/orchestrator/watchdog_loop.py to identify sentinel registration mechanism (monitored process list)
- [ ] T075 [US4] Add whatsapp_watcher entry to MONITORED_SENTINELS list in watchdog_loop.py with command `"uv run python sentinels/whatsapp_watcher.py"`
- [ ] T076 [US4] Update watchdog configuration (if separate config file exists) to include whatsapp_watcher monitoring

### Watchdog Testing

- [ ] T077 [US4] Test auto-restart: Start watchdog.py → find whatsapp_watcher PID → kill -9 PID → verify watchdog detects and restarts within 30 seconds
- [ ] T078 [US4] Test crash recovery: Introduce intentional unhandled exception in watcher → verify watchdog detects non-zero exit → restarts process
- [ ] T079 [US4] Test graceful stop: Send SIGTERM to watcher while managed by watchdog → verify clean shutdown → verify watchdog does NOT restart (expected behavior for SIGTERM)

### Acceptance Testing (US4)

- [ ] T080 [US4] Integration test: Start watchdog.py, verify whatsapp_watcher starts automatically, send test message, verify processing works under watchdog management
- [ ] T081 [US4] Reliability test: Run watcher under watchdog for 24 hours, manually kill process 3 times at random intervals, verify auto-restart each time

---

## Phase 7: Polish & Cross-Cutting Concerns

**Goal**: Documentation, verification, and production readiness

### Documentation

- [ ] T082 [P] Create phase-3-gold/sentinels/README.md with whatsapp_watcher setup instructions, environment variables, troubleshooting
- [ ] T083 [P] Update phase-3-gold/.env.example with all WhatsApp-specific variables and example values
- [ ] T084 [P] Add inline code comments in whatsapp_watcher.py explaining Playwright API usage, selector fallback logic, and deduplication algorithm

### Configuration Validation

- [ ] T085 Implement startup validation: check all required env vars are set, validate paths exist, fail fast with clear error messages if misconfigured
- [ ] T086 Add vault structure validation: verify /Needs_Action and /Logs directories exist and are writable at startup

### End-to-End Verification

- [ ] T087 Run complete flow test: Start watcher from scratch → scan QR code → send test messages with and without keywords → verify correct filtering, deduplication, and file creation
- [ ] T088 Verify all 7 YAML fields populated correctly in generated action files (source, sender, message_body, received_at, keywords_matched, chat_type, status)
- [ ] T089 Test edge case: WhatsApp Web DOM change simulation (rename CSS class) → verify fallback selectors work or graceful error logging occurs
- [ ] T090 Test network resilience: Disconnect WiFi during monitoring → reconnect → verify session recovery without re-authentication

### Performance Validation

- [ ] T091 Test message processing speed: Send batch of 50 messages with keywords → verify all processed within 5 seconds per performance goal
- [ ] T092 Test browser startup time: Measure watcher startup latency → verify < 15 seconds to first poll per performance goal
- [ ] T093 Monitor memory usage: Run watcher for 24 hours → verify memory footprint remains stable (no leaks)

---

## Implementation Strategy

### MVP Scope (Minimum Viable Product)

**Recommended MVP**: User Story 1 (P1) + User Story 2 (P2)

**Rationale**:
- US1 (Session Management) is foundational and required for all other features
- US2 (Message Filtering) delivers core value (automated message triage)
- US3 (Headless Mode) can initially run in headed mode for development/testing
- US4 (Watchdog Integration) can be added after core functionality is stable

**MVP Delivery**: Implement Phase 1 → Phase 2 → Phase 3 (US1) → Phase 4 (US2) → Test and iterate

### Incremental Delivery Plan

1. **Iteration 1**: US1 (Session Persistence)
   - Deliverable: Watcher maintains WhatsApp login across restarts
   - Test: Restart watcher 3 times, verify no QR code required

2. **Iteration 2**: US2 (Message Filtering)
   - Deliverable: Watcher creates action files for keyword-matching messages
   - Test: Send 10 messages (5 with keywords, 5 without), verify 5 files created

3. **Iteration 3**: US3 (Headless Mode)
   - Deliverable: Watcher runs without visible browser window
   - Test: Run in headless mode for 1 hour, process 20 messages

4. **Iteration 4**: US4 (Watchdog Integration)
   - Deliverable: Watcher auto-restarts on crash
   - Test: Kill process 5 times, verify restart each time

### Parallel Execution Opportunities

Tasks marked with **[P]** can be executed in parallel to reduce total implementation time:

**Phase 1 Parallel Set**:
- T004 (.env.example)
- T005 (.gitignore)
- T006 (session directory)

**Phase 2 Parallel Set**:
- T010-T012 (vault logging) can run parallel to T013 (config management)

**Phase 3 (US1) Parallel Set**:
- T014-T019 (session init script) independent from T020-T026 (main watcher setup)

**Phase 4 (US2) Parallel Set**:
- T030-T032 (DOM selectors)
- T038-T041 (keyword filtering)
- T042-T045 (deduplication)
All three can be developed in parallel, then integrated in T046-T052 (action file creation)

**Phase 7 Parallel Set**:
- T082-T084 (documentation) can run parallel to testing tasks

---

## Dependencies & Execution Order

### User Story Completion Order

```
Setup (Phase 1)
    ↓
Foundational (Phase 2)
    ↓
US1: Session Management (P1) ← MUST complete first
    ↓
US2: Message Filtering (P2) ← Requires US1
    ↓
US3: Headless Mode (P3) ← Requires US1 + US2
    ↓
US4: Watchdog Integration (P4) ← Requires US1 + US2 + US3
    ↓
Polish (Phase 7)
```

### Critical Path

The **critical path** (tasks that must be completed sequentially):

1. T001-T009: Environment setup
2. T010-T013: Foundational utilities
3. T020-T026: Persistent session in main watcher (US1 core)
4. T033-T037: Message polling loop (US2 depends on US1)
5. T046-T052: Action file creation (US2 core)
6. T069-T073: Signal handling (US4 depends on US2)
7. T074-T076: Watchdog registration (US4 final)

**Estimated Total**: ~93 tasks, ~40-50 hours of focused implementation

---

## Task Summary

**Total Tasks**: 93
**Parallelizable Tasks**: 15 (marked with [P])
**User Story Breakdown**:
- Setup (Phase 1): 9 tasks
- Foundational (Phase 2): 4 tasks
- US1 (Session Management): 16 tasks
- US2 (Message Filtering): 30 tasks
- US3 (Headless Mode): 9 tasks
- US4 (Watchdog Integration): 13 tasks
- Polish (Phase 7): 12 tasks

**Independent Test Criteria**:
- ✅ US1: Session persists across 3 restarts without QR code
- ✅ US2: 100% keyword detection accuracy (0 false positives/negatives in 20-message test)
- ✅ US3: Runs 1 hour in headless mode without crashes
- ✅ US4: Auto-restarts within 30 seconds after 5 forced terminations

**Next Command**: `/sp.implement` to execute tasks and write code
