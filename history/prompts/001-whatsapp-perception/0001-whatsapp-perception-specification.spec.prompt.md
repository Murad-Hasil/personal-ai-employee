---
id: 0001
title: WhatsApp Perception Specification
stage: spec
date: 2026-02-21
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-whatsapp-perception
branch: 001-whatsapp-perception
user: brownie
command: /sp.specify
labels: ["whatsapp", "perception", "gold-tier", "playwright", "sentinel"]
links:
  spec: specs/001-whatsapp-perception/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-whatsapp-perception/spec.md
  - specs/001-whatsapp-perception/checklists/requirements.md
tests:
  - Specification quality checklist validation (all items passed)
---

## Prompt

Create the technical specification for the WhatsApp Perception Layer (Gold Tier).

SCOPE:
1. Technology: Implement a Playwright-based Python Sentinel script ('whatsapp_watcher.py') as described on Page 8 of the blueprint.
2. Persistence: Configure persistent browser context (User Data Dir) so the AI stays logged into WhatsApp Web without re-scanning QR codes.
3. Intelligence: Implement keyword-based filtering. The script must only create .md files in /Needs_Action for messages containing high-value keywords like "urgent", "invoice", "payment", or "help".
4. Metadata: Generated files in /Needs_Action must include the sender's name/number, message body, and a timestamp in the YAML front-matter.
5. Integration: Ensure the script is compatible with the Phase 3 'watchdog.py' for auto-restart capabilities.

CONSTRAINTS:
- Must use 'playwright' in headless mode for background operation.
- Secrets (Session paths) must be stored in the .env file.
- All code must reside in the '/phase-3-gold/sentinels' directory.

## Response snapshot

Generated comprehensive technical specification for WhatsApp Perception Layer with:

**User Stories (4 prioritized)**:
- P1: Persistent WhatsApp session management (foundational capability)
- P2: Intelligent message filtering and action creation (core value)
- P3: Headless background operation (production readiness)
- P4: Watchdog integration for auto-restart (reliability)

**Functional Requirements (22)**:
- Playwright-based browser automation with persistent user data directory
- Configurable keyword-based filtering (case-insensitive)
- YAML front-matter metadata (7 required fields: source, sender, message_body, received_at, keywords_matched, chat_type, status)
- Deduplication via /Logs/whatsapp-processed.log
- Structured logging following existing sentinel patterns
- Graceful error handling (SIGTERM, KeyboardInterrupt, DOM changes)

**Success Criteria (8 measurable outcomes)**:
- 7-day session persistence without re-authentication
- 60-second message processing latency
- 100% keyword detection accuracy (zero false positives/negatives)
- 24-hour continuous headless operation
- 100% YAML front-matter completeness
- 100% deduplication accuracy
- 30-second watchdog recovery time
- 80% reduction in manual triage time

**Edge Cases (7)**:
- WhatsApp Web DOM changes
- Rapid message succession
- Storage limits
- Group vs direct messages
- Network connection drops
- Messages with attachments
- Multi-keyword matches

**Dependencies**:
- Playwright + Chromium binaries
- orchestrator.vault.Vault utility
- .env configuration (5 required variables)
- Existing vault structure (/Needs_Action, /Logs)

## Outcome

- ✅ Impact: Complete technical specification ready for planning phase. Zero [NEEDS CLARIFICATION] markers required - all ambiguities resolved using reasonable defaults from existing sentinel patterns (gmail_watcher, file_system_sentinel).
- 🧪 Tests: Specification quality checklist created and validated (all 12 items passed). Each user story includes independent test criteria and acceptance scenarios.
- 📁 Files: 2 files created (spec.md, checklists/requirements.md) on branch 001-whatsapp-perception
- 🔁 Next prompts: `/sp.plan` to design implementation architecture, or `/sp.clarify` if stakeholder wants to discuss tradeoffs (not required - spec is complete)
- 🧠 Reflection: Successfully applied learned patterns from existing Phase 1/2 sentinels (file_system_sentinel.py polling pattern, gmail_watcher.py deduplication log, shared vault.py logging). Constitution Principle III (Secrets Hygiene) and Principle V (Modular Agent Skills) directly informed requirement design.

## Evaluation notes (flywheel)

- Failure modes observed: None. Script execution followed SDD workflow correctly (Specify → Plan → Tasks → Implement). No implementation code created prematurely.
- Graders run and results (PASS/FAIL): Quality checklist PASS (12/12 items). Zero [NEEDS CLARIFICATION] markers. All success criteria are technology-agnostic and measurable.
- Prompt variant (if applicable): Standard /sp.specify command with detailed SCOPE/CONSTRAINTS sections
- Next experiment (smallest change to try): Consider adding performance benchmarks to non-functional requirements for message processing throughput under high load (50+ messages/second). Current spec assumes reasonable load (50 messages/5 seconds = 10/second).
