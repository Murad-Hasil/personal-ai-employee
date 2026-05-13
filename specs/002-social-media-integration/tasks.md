# Tasks: Social Media Integration Layer

**Input**: Design documents from `/specs/002-social-media-integration/`
**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are NOT explicitly requested in this feature specification, so test tasks are omitted per template guidance.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each platform.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Project structure**: `phase-3-gold/social/` for all social media code
- **Vault paths**: `/AI_Employee_Vault/` for all user-facing data
- All paths are absolute from repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, browser automation setup, and directory structure

- [X] T001 Create phase-3-gold/social/ directory structure with __init__.py
- [X] T002 Create phase-3-gold/social/platforms/ subdirectory with __init__.py
- [X] T003 Create phase-3-gold/social/skills/ subdirectory with __init__.py
- [X] T004 Create phase-3-gold/social/utils/ subdirectory with __init__.py
- [X] T005 Create phase-3-gold/social/.gitignore excluding *-session/ directories
- [X] T006 [P] Create AI_Employee_Vault/Logs/Screenshots/ directory for audit images
- [X] T007 [P] Create AI_Employee_Vault/Social_Calendar.md with initial schema structure
- [X] T008 [P] Install Playwright in phase-3-gold environment: uv pip install playwright
- [X] T009 Install Playwright Chromium browser: playwright install chromium
- [X] T010 [P] Install PyYAML for front-matter parsing: uv pip install pyyaml

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core utilities and base classes that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T011 Create phase-3-gold/social/utils/post_parser.py with parse_yaml_frontmatter() and validate_post_file() functions
- [X] T012 [P] Create phase-3-gold/social/utils/deduplicator.py with hash_content(), check_duplicate(), and log_publication() functions
- [X] T013 [P] Create phase-3-gold/social/utils/screenshot.py with capture_screenshot() and save_to_logs() functions
- [X] T014 [P] Create phase-3-gold/social/utils/selectors.py with fallback_selector_hierarchy() helper function
- [X] T015 Create phase-3-gold/social/platforms/base.py with abstract PlatformPublisher base class (validate_content, check_session_active, publish_post methods)
- [X] T016 Create phase-3-gold/social/auth_social.py interactive session initialization script with visible browser launch for manual login
- [X] T017 Add session persistence logic to auth_social.py: save cookies and localStorage to [platform]-session/ directories
- [X] T018 Add session verification to auth_social.py: reload page in new context to confirm no re-login required
- [X] T019 Create AI_Employee_Vault/Logs/social-executor.log as empty file with header comments
- [X] T020 Create AI_Employee_Vault/Logs/social-published.log with pipe-delimited format header

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - LinkedIn Post Approval Workflow (Priority: P1) 🎯 MVP

**Goal**: Implement end-to-end LinkedIn posting workflow with HITL approval, AI signature, and screenshot audit

**Independent Test**: Create test post in /Pending_Approval/SOCIAL_linkedin_test.md, move to /Approved/, verify executor publishes to LinkedIn with "Drafted by AI Employee" signature and screenshot saved to /Logs/Screenshots/

### Implementation for User Story 1

- [X] T021 [P] [US1] Create phase-3-gold/social/platforms/linkedin.py implementing LinkedInPublisher class extending PlatformPublisher base
- [X] T022 [US1] Add LinkedIn DOM selectors to linkedin.py: post_input_selectors = ['[data-testid="share-box-input"]', '[aria-label="Start a post"]', '.share-box-input']
- [X] T023 [US1] Implement validate_content() in linkedin.py: check content length ≤3000 characters and "Drafted by AI Employee" signature present
- [X] T024 [US1] Implement check_session_active() in linkedin.py: navigate to linkedin.com and verify post composer visible
- [X] T025 [US1] Implement publish_post() in linkedin.py: navigate to platform, find composer, enter content, click Post button
- [X] T026 [US1] Add post-publish confirmation wait in linkedin.py: wait for "Post successful" toast or post permalink visible (max 30 seconds)
- [X] T027 [US1] Add screenshot capture after LinkedIn publish: call screenshot.capture_screenshot() and save to /Logs/Screenshots/linkedin_[timestamp].png
- [X] T028 [US1] Create phase-3-gold/social/social_executor.py with watchdog file monitoring on AI_Employee_Vault/Approved/ directory
- [X] T029 [US1] Add on_created event handler to social_executor.py: validate filename matches SOCIAL_*.md pattern
- [X] T030 [US1] Add YAML parsing to social_executor.py: call post_parser.parse_yaml_frontmatter() to extract platform, content, metadata
- [X] T031 [US1] Add deduplication check to social_executor.py: call deduplicator.check_duplicate() with 7-day window before publishing
- [X] T032 [US1] Add platform publisher selection to social_executor.py: instantiate LinkedInPublisher when platform == "linkedin"
- [X] T033 [US1] Add publication orchestration to social_executor.py: call publisher.publish_post() and handle success/error
- [X] T034 [US1] Add YAML metadata update to social_executor.py: set published_at, screenshot_path, content_hash after successful publish
- [X] T035 [US1] Add file movement to social_executor.py: move file from /Approved/ to /Done/ after publication
- [X] T036 [US1] Add error handling to social_executor.py: on failure, set error_log in YAML, retain file in /Approved/, write to /Logs/social-executor.log
- [X] T037 [US1] Add session expiration detection to social_executor.py: if check_session_active() returns False, create /Needs_Action/SESSION_EXPIRED_linkedin.md notification
- [X] T038 [US1] Add deduplication logging to social_executor.py: call deduplicator.log_publication() after successful publish
- [X] T039 [US1] Create phase-3-gold/social/skills/generate_social_post.py with generate_post() function accepting source_type, source_path, platform, topic parameters
- [X] T040 [US1] Add CEO Briefing parsing to generate_social_post.py: read briefing file, extract key milestones and achievements
- [X] T041 [US1] Add LinkedIn-specific content formatting to generate_social_post.py: professional tone, 3000 char limit, append "Drafted by AI Employee" signature
- [X] T042 [US1] Add file creation to generate_social_post.py: write draft to /Pending_Approval/SOCIAL_linkedin_[timestamp].md with YAML front-matter

**Checkpoint**: At this point, LinkedIn posting should be fully functional - test by creating draft, approving, and verifying publication with screenshot

---

## Phase 4: User Story 2 - X (Twitter) Post Approval Workflow (Priority: P2)

**Goal**: Implement X (Twitter) posting workflow with character limit handling and HITL approval

**Independent Test**: Create test post in /Pending_Approval/SOCIAL_x_test.md (≤280 chars), move to /Approved/, verify executor publishes to X with AI signature and screenshot

### Implementation for User Story 2

- [X] T043 [P] [US2] Create phase-3-gold/social/platforms/x_twitter.py implementing XPublisher class extending PlatformPublisher base
- [X] T044 [US2] Add X (Twitter) DOM selectors to x_twitter.py: tweet_input_selectors = ['[data-testid="tweetTextarea_0"]', '[aria-label="Tweet text"]', '.public-DraftEditor-content']
- [X] T045 [US2] Implement validate_content() in x_twitter.py: check content length ≤280 characters and "Drafted by AI Employee" signature present
- [X] T046 [US2] Add character limit warning to x_twitter.py: if content >260 chars, log warning that AI signature may push over limit
- [X] T047 [US2] Implement check_session_active() in x_twitter.py: navigate to x.com and verify home timeline and compose button visible
- [X] T048 [US2] Implement publish_post() in x_twitter.py: navigate to platform, find tweet composer, enter content, click Post button
- [X] T049 [US2] Add post-publish confirmation wait in x_twitter.py: wait for tweet to appear in feed or success confirmation (max 30 seconds)
- [X] T050 [US2] Add screenshot capture after X publish: call screenshot.capture_screenshot() and save to /Logs/Screenshots/x_[timestamp].png
- [X] T051 [US2] Update social_executor.py platform selection: add XPublisher instantiation when platform == "x"
- [X] T052 [US2] Add X-specific content formatting to generate_social_post.py: concise tone, 280 char limit, hashtags, append "Drafted by AI Employee"
- [X] T053 [US2] Add truncation handling to generate_social_post.py: if content + signature >280 chars, truncate content with ellipsis and warn user in YAML

**Checkpoint**: At this point, X (Twitter) posting should be fully functional and independent of LinkedIn - test separately

---

## Phase 5: User Story 3 - Facebook/Instagram Post Approval Workflow (Priority: P3)

**Goal**: Implement Facebook and Instagram posting workflows with text-only validation and HITL approval

**Independent Test**: Create test Facebook post in /Pending_Approval/SOCIAL_facebook_test.md, move to /Approved/, verify executor publishes to Facebook with AI signature and screenshot

### Implementation for User Story 3

- [X] T054 [P] [US3] Create phase-3-gold/social/platforms/facebook.py implementing FacebookPublisher class extending PlatformPublisher base
- [X] T055 [US3] Add Facebook DOM selectors to facebook.py: post_input_selectors = ['[aria-label="Write a post..."]', '[role="textbox"][contenteditable]']
- [X] T056 [US3] Implement validate_content() in facebook.py: check content length ≤2200 characters and "Drafted by AI Employee" signature present
- [X] T057 [US3] Implement check_session_active() in facebook.py: navigate to facebook.com and verify page switcher and post input visible (active business page session)
- [X] T058 [US3] Implement publish_post() in facebook.py: navigate to platform, select business page, find composer, enter content, click Post button
- [X] T059 [US3] Add post-publish confirmation wait in facebook.py: wait for post to appear or success toast (max 30 seconds)
- [X] T060 [US3] Add screenshot capture after Facebook publish: call screenshot.capture_screenshot() and save to /Logs/Screenshots/facebook_[timestamp].png
- [X] T061 [P] [US3] Create phase-3-gold/social/platforms/instagram.py implementing InstagramPublisher class extending PlatformPublisher base
- [X] T062 [US3] Add Instagram DOM selectors to instagram.py: post_input_selectors (note: Instagram requires images for posts)
- [X] T063 [US3] Implement validate_content() in instagram.py: REJECT text-only posts with error "Instagram requires image attachment - text-only not supported"
- [X] T064 [US3] Implement check_session_active() in instagram.py: navigate to instagram.com and verify logged-in navigation bar visible (not login screen)
- [X] T065 [US3] Add text-only validation error to instagram.py: if no image path in YAML, return (False, "Image required") and log warning
- [X] T066 [US3] Update social_executor.py platform selection: add FacebookPublisher and InstagramPublisher instantiation when platform == "facebook" or "instagram"
- [X] T067 [US3] Add Facebook/Instagram-specific content formatting to generate_social_post.py: visual-first language, 2200 char limit, append "Drafted by AI Employee"
- [X] T068 [US3] Add Instagram image requirement check to generate_social_post.py: warn user that Instagram drafts will be rejected unless image path is added to YAML

**Checkpoint**: At this point, Facebook posting should work; Instagram should gracefully reject text-only posts with clear error message

---

## Phase 6: User Story 4 - Content Calendar and Scheduling (Priority: P4)

**Goal**: Enable Claude to proactively identify posting opportunities from CEO Briefings and Business Goals, populating Social_Calendar.md

**Independent Test**: Trigger CEO Briefing creation event, verify Claude generates Social_Calendar.md entries with suggested content and drafts in /Pending_Approval/

### Implementation for User Story 4

- [X] T069 [P] [US4] Create phase-3-gold/social/skills/suggest_calendar_entries.py with suggest_entries() function accepting briefing_path parameter
- [X] T070 [US4] Add CEO Briefing milestone extraction to suggest_calendar_entries.py: parse briefing for business successes, product launches, metrics achievements
- [X] T071 [US4] Add Business_Goals.md integration to suggest_calendar_entries.py: read goals file, identify completed or in-progress objectives
- [X] T072 [US4] Add shareable content detection to suggest_calendar_entries.py: filter milestones for public/professional appropriateness (exclude internal/confidential)
- [X] T073 [US4] Add calendar entry generation to suggest_calendar_entries.py: create opportunity entries with date, platform, title, source, suggested content, priority
- [X] T074 [US4] Add Social_Calendar.md update to suggest_calendar_entries.py: append new opportunities to "Upcoming Opportunities" section with proper Markdown formatting
- [X] T075 [US4] Add auto-draft trigger to suggest_calendar_entries.py: for high-priority opportunities, call generate_social_post.py to create draft immediately
- [X] T076 [US4] Add published archive update to social_executor.py: after successful publish, append entry to Social_Calendar.md "Published Archive" section with Done/ link and screenshot path
- [X] T077 [US4] Add calendar opportunity cleanup to suggest_calendar_entries.py: when draft is created, update opportunity status from "Not Drafted" to "Draft Created ([filename])"

**Checkpoint**: At this point, Social Calendar should automatically populate from CEO Briefings with posting suggestions and track published posts

---

## Phase 7: Watchdog Integration & Verification (Priority: P5)

**Purpose**: 24/7 monitoring integration and end-to-end verification

- [ ] T078 Update phase-3-gold/orchestrator/watchdog_loop.py: add social_executor to SENTINELS list with module="social.social_executor" and restart_delay=5
- [ ] T079 [P] Add multi-platform support to social_executor.py: parse platform field for "+" delimiter (e.g., "linkedin+x") and publish to all specified platforms sequentially
- [ ] T080 [P] Add partial failure handling to social_executor.py: if multi-platform post fails on one platform, log error, publish successfully to others, move file to /Done/ with error_log indicating which platform(s) failed
- [ ] T081 [P] Add Dashboard.md update to social_executor.py: after successful publish, append entry to Dashboard.md with link to screenshot and published post file in /Done/
- [ ] T082 Create test post file AI_Employee_Vault/Pending_Approval/SOCIAL_linkedin_verification_test.md with sample content and YAML front-matter
- [ ] T083 Manually move test file to AI_Employee_Vault/Approved/ to trigger executor workflow
- [ ] T084 Verify social_executor.py detects file, publishes to LinkedIn, captures screenshot, moves to /Done/, and updates Dashboard.md
- [ ] T085 Verify screenshot exists at AI_Employee_Vault/Logs/Screenshots/linkedin_[timestamp].png and shows published post
- [ ] T086 Verify published post file in AI_Employee_Vault/Done/ has YAML metadata updated with published_at, screenshot_path, content_hash
- [ ] T087 Verify AI signature "Drafted by AI Employee" appears in published LinkedIn post
- [ ] T088 [P] Test session expiration handling: clear linkedin-session/ directory, trigger post, verify executor creates /Needs_Action/SESSION_EXPIRED_linkedin.md
- [ ] T089 [P] Test deduplication: create identical post within 7 days, verify executor detects duplicate, moves to /Done/ with approval_status: duplicate_skipped
- [ ] T090 Run auth_social.py to initialize all 4 platform sessions (LinkedIn, X, Facebook, Instagram) and verify session persistence across restarts

**Checkpoint**: All platforms should be fully integrated with watchdog orchestrator and end-to-end workflow verified

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and production readiness

- [ ] T091 [P] Add comprehensive logging to all platform publishers: log pre-flight checks, DOM selector attempts, publish attempts, screenshot captures
- [ ] T092 [P] Add human-like delays to publish workflows: 2-5 second random delays between actions to avoid bot detection patterns
- [ ] T093 [P] Add Playwright anti-detection flags to auth_social.py and platform publishers: --disable-blink-features=AutomationControlled
- [ ] T094 [P] Add User-Agent spoofing to browser contexts: set realistic User-Agent string for each platform
- [ ] T095 [P] Add error context to social_executor.py logs: include platform, file path, YAML content, exception traceback in /Logs/social-executor.log
- [ ] T096 Update AI_Employee_Vault/Social_Calendar.md schema: add example entries for each platform with proper formatting
- [ ] T097 [P] Code cleanup: remove debug print statements, ensure consistent error handling across all publishers
- [ ] T098 [P] Security validation: verify *-session/ directories are in phase-3-gold/social/.gitignore and not committed
- [ ] T099 Run quickstart workflow validation: follow steps in plan.md quickstart guide, verify all steps work as documented
- [ ] T100 Create phase-3-gold/social/README.md with usage instructions, session refresh guidance, troubleshooting section

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3 → P4)
- **Watchdog Integration (Phase 7)**: Depends on at least User Story 1 (LinkedIn) completion for basic verification
- **Polish (Phase 8)**: Depends on all user stories being implemented

### User Story Dependencies

- **User Story 1 (P1) - LinkedIn**: Can start after Foundational (Phase 2) - No dependencies on other stories - **MVP TARGET**
- **User Story 2 (P2) - X/Twitter**: Can start after Foundational (Phase 2) - Independent of US1, shares social_executor.py and utils
- **User Story 3 (P3) - Facebook/Instagram**: Can start after Foundational (Phase 2) - Independent of US1/US2, shares social_executor.py and utils
- **User Story 4 (P4) - Social Calendar**: Can start after Foundational (Phase 2) - Enhances all platforms but doesn't block them

### Within Each User Story

- Platform publisher (linkedin.py, x_twitter.py, etc.) can be built in parallel with social_executor.py foundation
- generate_social_post.py content formatting for each platform can be added incrementally
- Session initialization (auth_social.py) should be tested once per platform after publisher is complete

### Parallel Opportunities

- **Phase 1 Setup**: T002-T010 can all run in parallel (different directories/files)
- **Phase 2 Foundational**: T012, T013, T014 (utils/) can run in parallel; T016-T018 (auth_social.py) are sequential
- **User Story 1**: T021 (linkedin.py) can run in parallel with T028 (social_executor.py foundation)
- **User Story 2**: T043 (x_twitter.py) and T052 (content formatting) can run in parallel
- **User Story 3**: T054 (facebook.py) and T061 (instagram.py) can run in parallel
- **Phase 7 Verification**: T088, T089, T090 (different test scenarios) can run in parallel after executor is working
- **Phase 8 Polish**: T091-T095 (logging, delays, anti-detection) can run in parallel

---

## Parallel Example: User Story 1 (LinkedIn MVP)

```bash
# After Foundational phase completes, launch these tasks together:

# Platform publisher development:
Task: "Create phase-3-gold/social/platforms/linkedin.py implementing LinkedInPublisher class"

# Executor foundation:
Task: "Create phase-3-gold/social/social_executor.py with watchdog file monitoring"

# Content generation skill:
Task: "Create phase-3-gold/social/skills/generate_social_post.py with generate_post() function"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only - LinkedIn)

1. Complete Phase 1: Setup (T001-T010)
2. Complete Phase 2: Foundational (T011-T020) - CRITICAL BLOCKER
3. Complete Phase 3: User Story 1 - LinkedIn (T021-T042)
4. **STOP and VALIDATE**: Create test LinkedIn post, approve, verify publication with screenshot
5. If successful, LinkedIn automation is production-ready (MVP achieved!)

### Incremental Delivery (Recommended)

1. **Foundation** (Phases 1-2) → Core infrastructure ready
2. **LinkedIn MVP** (Phase 3) → Test independently → Deploy (first platform live!)
3. **Add X/Twitter** (Phase 4) → Test independently → Deploy (second platform live!)
4. **Add Facebook/Instagram** (Phase 5) → Test independently → Deploy (three platforms live!)
5. **Add Social Calendar** (Phase 6) → Test integration → Deploy (proactive content suggestions!)
6. **Watchdog Integration** (Phase 7) → 24/7 autonomous operation
7. **Polish** (Phase 8) → Production hardening

Each phase adds value without breaking previous phases.

### Parallel Team Strategy

With multiple developers (or focused implementation):

1. Team completes Setup + Foundational together (Phases 1-2)
2. Once Foundational is done:
   - **Developer A**: User Story 1 (LinkedIn) - MVP priority
   - **Developer B**: User Story 2 (X/Twitter) - Parallel development
   - **Developer C**: User Story 3 (Facebook/Instagram) - Parallel development
   - **Developer D**: User Story 4 (Social Calendar) - Parallel development
3. Stories complete and integrate independently through shared social_executor.py

---

## Notes

- **[P] tasks** = different files, no dependencies on incomplete tasks
- **[Story] label** maps task to specific user story for traceability (US1=LinkedIn, US2=X, US3=Facebook/Instagram, US4=Calendar)
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- **Security critical**: Verify *-session/ directories are gitignored before first commit (T005, T098)
- **HITL enforcement**: social_executor.py monitors ONLY /Approved/ directory - no bypass paths (T028-T037)
- **Constitution compliance**: All tasks respect Four-Layer Architecture, Local-First, Secrets Hygiene, HITL Safety Gate, Modular Skills, Ralph Wiggum Loop

---

## Task Summary

**Total Tasks**: 100 tasks
- **Phase 1 (Setup)**: 10 tasks
- **Phase 2 (Foundational)**: 10 tasks (BLOCKING)
- **Phase 3 (US1 - LinkedIn)**: 22 tasks (MVP)
- **Phase 4 (US2 - X/Twitter)**: 11 tasks
- **Phase 5 (US3 - Facebook/Instagram)**: 15 tasks
- **Phase 6 (US4 - Social Calendar)**: 9 tasks
- **Phase 7 (Watchdog Integration)**: 13 tasks
- **Phase 8 (Polish)**: 10 tasks

**MVP Scope**: Phases 1-3 (42 tasks) delivers fully functional LinkedIn posting with HITL approval, AI signature, and screenshot audit

**Parallel Opportunities**: 35 tasks marked [P] can run in parallel within their phases

**Independent Stories**: Each user story (US1-US4) can be tested independently after Foundational phase completion
