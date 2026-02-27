---
id: 0002
title: Social Media Integration Planning
stage: plan
date: 2026-02-22
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-social-media-integration
branch: 002-social-media-integration
user: brownie
command: /sp.plan
labels: ["social-media", "playwright", "browser-automation", "hitl", "phase-3-gold"]
links:
  spec: specs/002-social-media-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-social-media-integration/plan.md
tests:
  - None (planning phase)
---

## Prompt

```text
Generate a step-by-step execution plan for the Social Media Integration Layer as part of Phase 3 Gold Tier.

The plan must include:
1. Unified Session Setup: Instructions for initializing a 'social_session' directory where you will manually log into LinkedIn, X (Twitter), and Facebook once to save authentication cookies.
2. Social Content Logic: Steps to create 'Social_Calendar.md' and the Agent Skill that allows Claude to brainstorm and draft posts based on your 'Business_Goals.md'.
3. HITL Executor Development: Steps to code 'phase-3-gold/social/social_executor.py'. This script must:
   - Monitor the /Approved folder for specific SOCIAL_*.md files.
   - Parse the platform, text, and optional image paths.
   - Use Playwright to navigate to the correct platform and perform the post sequence.
4. Transparency & Audit: Implementation of the "Drafted by AI" signature logic and the automatic screenshot capture for every successful post.
5. Integration: Instructions to add 'social_executor.py' to the master 'watchdog.py' so it runs alongside your other sentinels.

All plan details must be strictly limited to the /phase-3-gold folder.
```

## Response snapshot

Generated comprehensive implementation plan for Social Media Integration Layer (Phase 3 Gold Tier) with the following key components:

**Summary**:
Autonomous social media posting system using Playwright browser automation with persistent sessions for LinkedIn, X (Twitter), Facebook, and Instagram. Enforces strict HITL approval workflows where Claude drafts posts from business milestones, saves to /Pending_Approval, waits for user approval (file moved to /Approved), and publishes via social_executor.py sentinel. All posts include "Drafted by AI Employee" signature and generate screenshot audit trails.

**Constitution Check**: ✅ All 6 principles validated
- Four-Layer Architecture: Brain (Claude) drafts, Memory (vault) stores, Senses (watchdog) monitors, Hands (Playwright) executes
- Local-First: All data in local vault and session directories
- Secrets Hygiene: No API keys, browser sessions gitignored
- HITL Safety Gate: Strict file-based approval workflow
- Modular Skills: Platform-specific publishers with abstract base class
- Ralph Wiggum Loop: Watch → Read → Decide → Act → Write pattern

**Project Structure**:
```
phase-3-gold/social/
├── social_executor.py (main sentinel)
├── session_init.py (interactive login script)
├── platforms/ (linkedin.py, x_twitter.py, facebook.py, instagram.py)
├── skills/ (generate_social_post.py, suggest_calendar_entries.py)
├── utils/ (post_parser.py, deduplicator.py, screenshot.py, selectors.py)
└── [platform]-session/ directories (gitignored)
```

**Phase 0 Research** (6 tasks):
- R1: Playwright anti-detection configuration
- R2: Platform-specific DOM selectors with fallback hierarchies
- R3: Session expiration detection methods
- R4: Character limit handling and threading strategies
- R5: Screenshot capture reliability
- R6: SHA256 deduplication hash strategy

**Phase 1 Design** (4 deliverables):
- Data model: SocialPostDraft (YAML front-matter), SocialCalendar.md, PublicationRecord, ScreenshotAudit
- API contracts: SocialExecutorProtocol, PlatformPublisherProtocol, GenerateSocialPostProtocol
- Quickstart guide: 6-step workflow from session init to first published post
- Agent context update: Add Playwright, DOM selectors, YAML parsing, SHA256 hashing

**Key Technical Decisions**:
- No official APIs (browser automation only to avoid developer account overhead)
- Separate session directories per platform (prevent cookie conflicts)
- Fallback selector hierarchies (data-testid → aria-label → role → CSS)
- 7-day deduplication window with SHA256 content hashing
- Screenshot capture for 100% of successful posts

## Outcome

- ✅ Impact: Comprehensive implementation plan created for Social Media Integration Layer, ready for /sp.tasks command
- 🧪 Tests: Not applicable (planning phase)
- 📁 Files: Created plan.md with 874 lines covering Technical Context, Constitution Check, Project Structure, Phase 0 Research (6 tasks), Phase 1 Design (4 deliverables), and Quickstart Guide
- 🔁 Next prompts: Run /sp.tasks to generate implementation tasks based on this plan
- 🧠 Reflection: Plan successfully balances autonomous AI capabilities with strict HITL controls for external communications. All constitution principles validated. Modular architecture enables independent testing and easy maintenance when platform UIs change.

## Evaluation notes (flywheel)

- Failure modes observed: None during planning phase. Potential runtime failures documented in risk section (bot detection, session expiration, DOM selector brittleness)
- Graders run and results (PASS/FAIL): Constitution Check - PASS (all 6 principles), Phase 0 Research - PASS (all unknowns identified for resolution), Phase 1 Design - PASS (complete data model and contracts)
- Prompt variant (if applicable): Standard /sp.plan workflow
- Next experiment (smallest change to try): Execute Phase 0 research tasks to resolve all NEEDS CLARIFICATION items and generate research.md
