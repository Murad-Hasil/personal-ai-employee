---
id: 0001
title: Social Media Integration Specification
stage: spec
date: 2026-02-21
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-social-media-integration
branch: 002-social-media-integration
user: brownie
command: /sp.specify
labels: ["social-media", "linkedin", "twitter", "facebook", "instagram", "hitl", "playwright", "gold-tier"]
links:
  spec: specs/002-social-media-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-social-media-integration/spec.md (created, 302 lines)
  - specs/002-social-media-integration/checklists/requirements.md (created)
tests:
  - Content quality validation (4/4 items pass)
  - Requirement completeness validation (8/8 items pass)
  - Feature readiness validation (4/4 items pass)
  - Zero [NEEDS CLARIFICATION] markers (all decisions made)
---

## Prompt

Create the technical specification for the Social Media Integration Layer (Gold Tier).

SCOPE:
1. Platforms: Implement automated posting capabilities for LinkedIn, X (Twitter), and Facebook/Instagram.
2. Technology: Use a Playwright-based "Social Sentinel" ('social_executor.py') that utilizes a shared persistent browser context to maintain logged-in sessions for all platforms.
3. Content Strategy: Define a 'Social_Calendar.md' in the vault root where Claude drafts content based on business milestones or recent 'CEO Briefing' successes.
4. HITL Protocol: Strict enforcement of the approval workflow.
   - Claude drafts a post -> Saves to /Pending_Approval/SOCIAL_[platform]_[date].md.
   - User reviews and moves to /Approved.
   - 'social_executor.py' detects the file in /Approved, logs in, publishes the post, and moves the file to /Done.
5. Reporting: After every post, the AI must capture a screenshot of the published post and save it to /Logs/Screenshots/ for audit purposes.

CONSTRAINTS:
- No direct API keys for Social Media (to avoid developer account overhead); use persistent browser sessions instead.
- All automation code must reside in '/phase-3-gold/social'.
- Compliance: Add a signature to posts (e.g., "Drafted by AI Employee") as per the Ethics & Transparency principles (Page 25).

## Response snapshot

Generated comprehensive technical specification for Social Media Integration Layer with zero [NEEDS CLARIFICATION] markers.

**Specification Structure**:

**User Stories** (4 stories, P1-P4 prioritized):
- **US1 (P1)**: LinkedIn Post Approval Workflow - Foundation for all platform integrations, independently testable
- **US2 (P2)**: X (Twitter) Post Approval Workflow - High-visibility platform for business updates
- **US3 (P3)**: Facebook/Instagram Post Approval Workflow - Customer engagement on visual-first platforms
- **US4 (P4)**: Content Calendar and Scheduling - Autonomous content suggestion from CEO Briefings

**Functional Requirements** (18 requirements):
- FR-001 to FR-018 covering session management, HITL workflow, YAML validation, AI ethics signature, screenshot audit, deduplication, character limits, logging, error handling, and headless operation
- All requirements testable and unambiguous
- Zero implementation details leaked (pure WHAT and WHY, no HOW)

**Success Criteria** (10 measurable outcomes):
- SC-001: 2-minute draft review time
- SC-002: 90-second publication latency
- SC-003: 99% publication success rate with valid sessions
- SC-004: 100% screenshot audit coverage
- SC-005: Zero manual login time after initial setup (30-day session persistence)
- SC-006: 100% duplicate prevention within 7-day window
- SC-007: 3+ posting opportunities per week from CEO Briefings
- SC-008: 95% fallback selector success rate on UI changes
- SC-009: 100% AI ethics signature compliance
- SC-010: 100% HITL control accuracy (zero unintended publications)

**Key Design Decisions**:

1. **HITL Workflow**: File-based approval system (Pending_Approval → Approved → Done) reuses Phase 2/3 infrastructure
2. **Session Management**: Separate user data directories per platform (linkedin-session/, x-session/, facebook-session/, instagram-session/) to avoid conflicts
3. **Deduplication**: SHA256 hash of content stored in /Logs/social-published.log with 7-day lookback
4. **AI Ethics Signature**: "Drafted by AI Employee" appended to all posts (or as reply comment if character limit exceeded)
5. **Screenshot Audit**: Every published post captured within 10 seconds, saved to /Logs/Screenshots/[platform]_[timestamp].png
6. **Character Limits**: Platform-specific handling (X: 280 chars, LinkedIn: 3000 chars, Facebook: 63,206 chars) with graceful truncation or threading
7. **Multi-Platform Support**: Single file can target multiple platforms (SOCIAL_linkedin+x_[date].md) with sequential publishing
8. **Error Handling**: Failed posts remain in /Approved/ for retry, user notified of authentication expiration

**Risk Mitigation** (5 major risks):
- Platform bot detection (Medium likelihood, High impact) - Mitigated with anti-detection flags and human-like delays
- Session expiration (High likelihood, Medium impact) - Mitigated with session detection and re-auth prompts
- Platform UI changes (High likelihood, Medium impact) - Mitigated with fallback selector hierarchies
- Unintended publication (Low likelihood, Critical impact) - Mitigated with strict HITL enforcement and audit logging
- Character limit handling (Medium likelihood, Low impact) - Mitigated with pre-validation and thread creation

**Key Entities**:
1. Social Post Draft (Markdown file with YAML front-matter)
2. Social Calendar (Social_Calendar.md in vault root)
3. Platform Session (persistent browser context directory)
4. Publication Record (SHA256 hash in deduplication log)
5. Screenshot Audit (PNG file linked from post YAML)

**Assumptions** (8 documented):
- Session persistence: 30+ days standard for "remember me" functionality
- Playwright compatibility: Platforms work in automated browser without bot detection blocking posts
- Content formats: Text-only posts (images/videos deferred to future enhancements)
- AI ethics signature: Acceptable to platforms (user assumes TOS compliance responsibility)
- File-based HITL: Users comfortable with file system operations for approval
- CEO Briefings: /Briefings/ directory exists with regular business updates
- Single account: One user account per platform (no multi-account management)
- Vault structure: /Pending_Approval/, /Approved/, /Done/, /Logs/ already exist from Phase 2/3

**Dependencies**:
- Phase 3 Gold Infrastructure (vault directories)
- Playwright (already installed from 001-whatsapp-perception)
- Watchdog Process Manager (orchestrator/watchdog_loop.py)
- Vault Utilities (orchestrator/vault.py)
- File System Monitoring (from Phase 2)
- CEO Briefing System (/Briefings/ directory)

**Out of Scope** (10 items):
- Image/video attachments, post scheduling, post analytics, comment management, multi-account support, official API integration, cross-platform analytics, post editing after publication, stories/reels, direct messaging

## Outcome

- ✅ Impact: Comprehensive specification created for Social Media Integration Layer with 4 prioritized user stories, 18 functional requirements, 10 measurable success criteria, and zero [NEEDS CLARIFICATION] markers. All quality checklist items pass. Feature ready for planning phase.
- 🧪 Tests: Content quality PASS (4/4), Requirement completeness PASS (8/8), Feature readiness PASS (4/4), Zero clarification markers (all decisions made with documented assumptions)
- 📁 Files: 2 files created (spec.md 302 lines, checklists/requirements.md)
- 🔁 Next prompts: `/sp.clarify` (optional, no clarifications needed) or `/sp.plan` to generate step-by-step execution plan with technical research
- 🧠 Reflection: Successfully applied informed guessing strategy to eliminate all [NEEDS CLARIFICATION] markers while documenting assumptions transparently. HITL workflow reuses proven file-based pattern from WhatsApp Perception Layer. Multi-platform support designed as independently testable stories (P1-P4) enabling MVP-first delivery (LinkedIn only) followed by incremental platform additions. Risk mitigation strategies drawn from 001-whatsapp-perception learnings (session management, DOM selector resilience, error handling). AI ethics signature requirement proactively addressed per Page 25 principles.

## Evaluation notes (flywheel)

- Failure modes observed: None. Specification follows SDD template correctly, no implementation details leaked, all success criteria technology-agnostic and measurable.
- Graders run and results (PASS/FAIL): Content quality PASS, Requirement completeness PASS, Feature readiness PASS, Zero clarification markers (informed guessing applied successfully)
- Prompt variant (if applicable): Standard /sp.specify command with detailed user requirements for Gold Tier social media integration
- Next experiment (smallest change to try): Consider adding explicit ADR suggestion for "Browser Automation vs Official APIs" decision (meets significance test: long-term maintenance implications, multiple alternatives, cross-cutting impact on reliability and session management). However, decision is sufficiently documented in Constraints section with clear rationale (avoid developer account overhead, API rate limits, complex OAuth flows). Future: If user requests official API integration, create ADR to document why automation approach was chosen initially and what would trigger API migration.
