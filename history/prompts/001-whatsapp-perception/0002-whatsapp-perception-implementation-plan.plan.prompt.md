---
id: 0002
title: WhatsApp Perception Implementation Plan
stage: plan
date: 2026-02-21
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-whatsapp-perception
branch: 001-whatsapp-perception
user: brownie
command: /sp.plan
labels: ["whatsapp", "playwright", "sentinel", "phase-3-gold", "architecture"]
links:
  spec: specs/001-whatsapp-perception/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-whatsapp-perception/plan.md
  - specs/001-whatsapp-perception/research.md
tests:
  - Constitution Check (all 6 principles PASS)
  - Research task verification (6/6 resolved)
---

## Prompt

Generate a step-by-step execution plan for the WhatsApp Perception Layer as part of Phase 3 Gold Tier.

The plan must include:
1. Environment Setup: Installation of Playwright and necessary browser binaries within the WSL environment.
2. Session Management: Instructions for initializing a persistent Chrome user data directory to maintain the WhatsApp login session.
3. Sentinel Development: Steps to code 'phase-3-gold/sentinels/whatsapp_watcher.py' using the logic on Page 8, including headless browser initialization and chat list scanning.
4. Keyword Extraction Logic: Implementation details for the filter that identifies "urgent" or "business-related" messages.
5. Vault Integration: Steps to ensure the watcher writes standardized .md files to /AI_Employee_Vault/Needs_Action.
6. Reliability: Instructions to register the new WhatsApp Sentinel with the existing 'watchdog.py' to ensure 24/7 uptime.

All plan details must be strictly limited to the /phase-3-gold folder.

## Response snapshot

Generated comprehensive implementation plan (plan.md) and research documentation (research.md) for WhatsApp Perception Layer.

**Plan Structure**:

**Technical Context**:
- Python 3.12, Playwright (browser automation), python-dotenv, frontmatter (YAML)
- Target: WSL2/Linux, headless operation, 30s polling, 99.5% uptime
- Performance: 50 messages/5s, <15s browser startup
- Constraints: Zero false positives/negatives, graceful DOM change handling

**Constitution Check (6/6 PASS)**:
- ✅ Four-Layer Architecture: Sentinel is pure observation layer (Senses)
- ✅ Local-First: All data in /AI_Employee_Vault (vault remains source of truth)
- ✅ Secrets Hygiene: Session path in WHATSAPP_USER_DATA_DIR env var, no vault secrets
- ✅ HITL Safety: NOT APPLICABLE - observation only, writes to /Needs_Action for downstream review
- ✅ Modular Skills: Standalone whatsapp_watcher.py following sentinel pattern
- ✅ Ralph Wiggum Loop: Watch → Read → Decide (config) → Act (write) → Write (log) → Loop

**Project Structure**:
- Source: phase-3-gold/sentinels/whatsapp_watcher.py (NEW)
- Modifications: vault.py (.log method if missing), watchdog_loop.py (register sentinel)
- Vault outputs: /Needs_Action/whatsapp-*.md, /Logs/whatsapp-watcher.log, /Logs/whatsapp-processed.log

**Phase 0 Research (6 tasks resolved)**:
1. Playwright: Use `launch_persistent_context()` with fallback selector hierarchy
2. Session: Persistent user data directory, auto cookie/localStorage management
3. DOM Selectors: data-testid → aria-label → role → CSS fallback strategy
4. Headless: Confirmed working with `--disable-blink-features=AutomationControlled`
5. Deduplication: SHA256(sender:body:timestamp_ms) stored in append-only log
6. Watchdog: Register in watchdog_loop.py monitored processes list

**Phase 1 Design (detailed in plan.md)**:
- 5 Entities: WhatsApp Message, Action File, Browser Session, Keyword Filter, Deduplication Log
- YAML Schema: 7 required fields (source, sender, message_body, received_at, keywords_matched, chat_type, status)
- Example action file with full YAML front-matter and Markdown body
- Quickstart guide: Prerequisites, .env setup, first run QR scan, testing, troubleshooting

**Key Design Decisions**:
- Polling (30s) vs WebSocket: Polling chosen (simpler, matches sentinel patterns)
- Session: Playwright persistent context (built-in, automatic)
- Keyword matching: Case-insensitive substring (`in` operator)
- Deduplication: Append-only log + memory set (O(1) lookup)
- Error handling: Try/except + 3 retries + exponential backoff

**Risk Mitigation**:
- DOM changes: Fallback selectors + graceful logging
- Headless detection: Anti-automation flags disabled
- Session expiration: QR code element detection + re-auth prompt
- Watchdog integration: Follow existing Phase 2 gmail_watcher pattern

## Outcome

- ✅ Impact: Complete architectural plan with zero constitution violations. All 6 research unknowns resolved. Ready for `/sp.tasks` to generate implementation tasks.
- 🧪 Tests: Constitution Check (6/6 PASS), Research verification (6/6 resolved), Complexity tracking (0 violations), Re-evaluation post-design (PASS)
- 📁 Files: 2 files created (plan.md, research.md) totaling ~1100 lines of detailed architecture and research
- 🔁 Next prompts: `/sp.tasks` to generate dependency-ordered implementation tasks from plan.md
- 🧠 Reflection: Successfully applied Constitution Check gate before and after design. Research phase provided concrete technical decisions (Playwright API, selectors, deduplication) that eliminated all "NEEDS CLARIFICATION" items from Technical Context. Plan maintains clean Four-Layer separation (Sentinel = Senses, no Brain logic).

## Evaluation notes (flywheel)

- Failure modes observed: None. Plan follows SDD workflow correctly (Specify → Plan → Tasks → Implement). No code written prematurely.
- Graders run and results (PASS/FAIL): Constitution Check PASS (6/6), Research completion PASS (6/6 tasks), Complexity tracking PASS (0 unjustified violations)
- Prompt variant (if applicable): Standard /sp.plan command with detailed user requirements for Phase 3 Gold Tier
- Next experiment (smallest change to try): Consider adding ADR (Architecture Decision Record) for "Polling vs WebSocket" decision - meets significance test (long-term consequences, multiple alternatives, cross-cutting impact on sentinel architecture). Suggest: `/sp.adr "WhatsApp Monitoring: Polling vs WebSocket Event Listeners"`
