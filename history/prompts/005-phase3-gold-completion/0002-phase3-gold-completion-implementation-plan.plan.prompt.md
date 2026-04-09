---
id: "0002"
title: Phase 3 Gold Tier implementation plan
stage: plan
date: 2026-02-28
surface: agent
model: claude-sonnet-4-6
feature: 005-phase3-gold-completion
branch: 005-phase3-gold-completion
user: Murad Hasil
command: /sp.plan
labels: ["phase3-gold", "odoo", "invoice", "financial-health", "file-locking", "startup-validation", "log-sanitizer", "cleanup", "plan"]
links:
  spec: specs/005-phase3-gold-completion/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-phase3-gold-completion/plan.md
  - specs/005-phase3-gold-completion/research.md
  - specs/005-phase3-gold-completion/data-model.md
tests:
  - Constitution Check gate — all 6 principles PASS
---

## Prompt

Generate a step-by-step execution plan for the final completion of Phase 3: Gold Tier, focusing on User Story 1 (Detection), Phase 7 (Dashboard), and Phase 8 (Polish).

The plan must include:
1. Detection Workflow (US1): Steps to build 'invoice_request_watcher.py' and 'extract_invoice_details.py'. Define the regex patterns for multi-currency amounts and relative dates.
2. Odoo Integration (US1): A sequence for 'create_draft_invoice.py' to handle partner matching (email/phone) and draft creation, culminating in 'generate_approval_request.py'.
3. Financial Health Integration (Phase 7): Steps to create the 'fetch_financial_health.py' module and the logic to inject live Odoo data into 'Dashboard.md'.
4. System Hardening (Phase 8):
   - Implementation plan for startup health checks in 'watchdog_loop.py'.
   - Detailed plan for 'graceful degradation' if the Odoo server is unreachable.
   - Concurrency safety steps using file locking for 'Bank_Transactions.md'.
5. Security Audit: A checklist for 'T120' to verify log sanitization and credential protection.
6. Refactoring: A step to identify and remove all temporary/debug files created during the social media testing.

All plan details must be strictly limited to the /phase-3-gold folder and comply with the 200-line constitution limit.

## Response snapshot

Generated a 7-group implementation plan covering all 22 functional requirements. Investigated the existing codebase first (via Explore agent) to ground the plan in actual file state. Key findings: (1) extract_invoice_details.py missing "invoice [Name] for" regex — specific patterns provided; (2) add_transaction_entry call may be mismatched — verify and rename to add_transaction_row; (3) invoice_request_watcher.py not registered in watchdog_loop.py; (4) fetch_financial_health.py does not exist — full implementation plan provided; (5) startup validation exists but lacks STARTUP_ERROR.md creation and env var checks. Produced research.md, data-model.md, and plan.md with constitution check gate (all 6 principles pass). Identified 2 ADR candidates.

## Outcome

- ✅ Impact: Complete implementation plan produced with 7 dependency-ordered groups (A=Cleanup, B=Foundation fixes, C=File locking, D=US1 core flow, E=Phase 7 dashboard, F=Phase 8 startup validation, G=Verification). Each group has specific file targets, implementation steps, and acceptance tests. Ready for /sp.tasks.
- 🧪 Tests: Constitution Check — all 6 principles PASS
- 📁 Files: specs/005-phase3-gold-completion/plan.md, research.md, data-model.md
- 🔁 Next prompts: `/sp.tasks` to generate testable task breakdown; then `/sp.implement` to execute; consider `/sp.adr dashboard-update-strategy` and `/sp.adr bank-transactions-file-locking`
- 🧠 Reflection: Grounding the plan in actual file inspection (via Explore agent) was essential. The function name mismatch (add_transaction_entry vs add_transaction_row) and missing regex patterns would not have been discoverable from the spec alone. Always investigate before planning.

## Evaluation notes (flywheel)

- Failure modes observed: Plan required Explore agent investigation of 6 files — if any file had been over 200 lines and split into sub-modules, the agent might have missed the split file and reported incomplete state. Plan should specify: "check for *_helpers.py variants alongside each target file."
- Graders run and results (PASS/FAIL): Constitution Check gate — PASS (all 6 principles)
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a "file line count audit" step as the first task in /sp.tasks to catch pre-existing 200-line violations before implementation begins.
