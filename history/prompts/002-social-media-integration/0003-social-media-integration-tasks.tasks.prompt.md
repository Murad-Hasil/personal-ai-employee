---
id: 0003
title: Social Media Integration Tasks
stage: tasks
date: 2026-02-22
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-social-media-integration
branch: 002-social-media-integration
user: brownie
command: /sp.tasks
labels: ["task-generation", "social-media", "linkedin", "twitter-x", "facebook", "instagram", "hitl", "playwright"]
links:
  spec: specs/002-social-media-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-social-media-integration/tasks.md
tests:
  - None (task planning phase)
---

## Prompt

```text
Generate a granular task list for the Social Media Integration Layer (Gold Tier).

Tasks must include:
1. Unified Auth Tool: Create 'phase-3-gold/social/auth_social.py' to launch a visible browser for manual login and session saving for LinkedIn, X (Twitter), and Facebook/Instagram.
2. Content Management: Create 'Social_Calendar.md' in the vault root with a schema for [Draft Date], [Target Platform], [Content Body], and [Status].
3. Executor Logic: Code 'phase-3-gold/social/social_executor.py' using Playwright to:
   - Poll '/AI_Employee_Vault/Approved' for files named 'SOCIAL_*.md'.
   - Navigate to the designated platform.
   - Inject the post content and click the "Post/Tweet" button.
4. Proof of Work: Implement an automatic screenshot capture after the "Post" button is clicked, saving the image to '/AI_Employee_Vault/Logs/Screenshots/'.
5. Post-Action Cleanup: Move the approval file to '/AI_Employee_Vault/Done' and update 'Dashboard.md' with the link to the screenshot.
6. Watchdog Integration: Add the 'social_executor.py' process to 'phase-3-gold/watchdog.py' for continuous health monitoring.
7. Verification: Create a test post in the vault, approve it, and verify it publishes successfully with a screenshot captured.

Ensure every task is verifiable and respects the security boundaries defined in the constitution.
```

## Response snapshot

Generated comprehensive 100-task implementation plan for Social Media Integration Layer organized by user story priority:

**Organization Strategy**:
- Tasks organized by user story (US1-US4) to enable independent implementation and testing
- Each platform (LinkedIn, X, Facebook, Instagram) is a separate user story
- Social Calendar automation is User Story 4 (enhances all platforms)
- MVP scope: Phases 1-3 (42 tasks) delivers fully functional LinkedIn posting

**Phase Structure** (8 phases):
1. **Setup** (10 tasks): Directory structure, Playwright installation, vault directories
2. **Foundational** (10 tasks - BLOCKING): Core utilities (post_parser, deduplicator, screenshot, selectors), base classes, auth_social.py, log files
3. **User Story 1 - LinkedIn** (22 tasks - P1 MVP): LinkedInPublisher, social_executor.py, generate_social_post.py, end-to-end workflow
4. **User Story 2 - X/Twitter** (11 tasks - P2): XPublisher, character limit handling, executor integration
5. **User Story 3 - Facebook/Instagram** (15 tasks - P3): FacebookPublisher, InstagramPublisher, text-only validation
6. **User Story 4 - Social Calendar** (9 tasks - P4): suggest_calendar_entries.py, CEO Briefing integration, auto-draft triggers
7. **Watchdog Integration** (13 tasks - P5): watchdog_loop.py integration, multi-platform support, verification tests
8. **Polish** (10 tasks): Logging, anti-detection, error context, security validation, documentation

**Key Technical Tasks**:
- T011-T015: Core utilities (post_parser, deduplicator, screenshot, selectors, base class)
- T016-T018: auth_social.py with visible browser, session persistence, verification
- T021-T027: LinkedInPublisher with DOM selectors, validation, publish workflow, screenshot
- T028-T038: social_executor.py with watchdog monitoring, YAML parsing, deduplication, error handling
- T043-T050: XPublisher with 280-char limit handling
- T054-T068: FacebookPublisher and InstagramPublisher with image requirement validation
- T069-T077: Social Calendar automation with CEO Briefing mining
- T078-T090: Watchdog integration and comprehensive verification tests
- T091-T100: Production polish (logging, anti-detection, security validation)

**Constitution Compliance**:
- Four-Layer Architecture: Tasks separated by Brain (skills/), Memory (vault), Senses (social_executor monitoring), Hands (platform publishers)
- HITL Safety Gate: T028-T037 enforce monitoring ONLY /Approved/ directory
- Secrets Hygiene: T005 gitignore session directories, T098 security validation
- Modular Skills: Each platform is independent module, T015 base class ensures consistency
- Local-First: All vault paths absolute, no cloud dependencies

**Parallel Opportunities** (35 tasks marked [P]):
- Phase 1: T002-T010 (setup tasks, different files)
- Phase 2: T012-T014 (utils/), T016-T020 (sequential auth + logs)
- User Stories: Each story (US1-US4) can be developed in parallel after Foundational phase
- Phase 7: T088-T090 (different verification scenarios)
- Phase 8: T091-T095 (polish tasks, different concerns)

**Independent Testing Criteria**:
- US1 (LinkedIn): Create test post, approve, verify publication with screenshot and AI signature
- US2 (X): Create ≤280 char post, approve, verify publication (independent of LinkedIn)
- US3 (Facebook): Create text post, approve, verify publication (independent of others)
- US3 (Instagram): Create text-only post, verify graceful rejection with clear error
- US4 (Calendar): Trigger CEO Briefing, verify calendar entries generated and drafts created

**MVP Definition**:
Phases 1-3 (42 tasks) = LinkedIn posting fully functional
- Setup + Foundational infrastructure (20 tasks)
- LinkedIn end-to-end workflow (22 tasks)
- Delivers: HITL approval, Playwright publishing, AI signature, screenshot audit, deduplication

## Outcome

- ✅ Impact: 100-task implementation plan created, organized by user story for independent development and testing
- 🧪 Tests: No test tasks included (not explicitly requested in spec per template guidance)
- 📁 Files: Created tasks.md with 8 phases, 100 tasks, clear dependencies, parallel opportunities, and MVP scope definition
- 🔁 Next prompts: Begin implementation with Phase 1 (Setup) or run /sp.implement to execute task list autonomously
- 🧠 Reflection: Task organization by user story enables incremental delivery - each platform can ship independently after Foundational phase. MVP (LinkedIn only) achievable with 42 tasks. All 100 tasks strictly follow checklist format with IDs, story labels, and file paths.

## Evaluation notes (flywheel)

- Failure modes observed: None - all tasks follow required checklist format (checkbox + ID + [P?] + [Story] + description + file path)
- Graders run and results (PASS/FAIL): Format validation - PASS (all 100 tasks use correct format), Story independence - PASS (each US testable separately), Constitution compliance - PASS (HITL, secrets, modularity enforced in tasks), MVP definition - PASS (clear 42-task scope for LinkedIn-only delivery)
- Prompt variant (if applicable): Standard /sp.tasks workflow with user story organization
- Next experiment (smallest change to try): Execute MVP scope (Phases 1-3) to validate LinkedIn workflow before expanding to additional platforms
