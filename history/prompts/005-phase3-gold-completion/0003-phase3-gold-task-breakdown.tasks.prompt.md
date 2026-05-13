---
id: "0003"
title: Phase 3 Gold Tier task breakdown
stage: tasks
date: 2026-02-28
surface: agent
model: claude-sonnet-4-6
feature: 005-phase3-gold-completion
branch: 005-phase3-gold-completion
user: Murad Hasil
command: /sp.tasks
labels: ["phase3-gold", "tasks", "invoice", "odoo", "financial-health", "file-locking", "log-sanitizer", "cleanup", "us1", "us2", "us3"]
links:
  spec: specs/005-phase3-gold-completion/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-phase3-gold-completion/tasks.md
tests:
  - US1 independent test: drop invoice file → Odoo draft + approval file within 30s
  - US2 independent test: fetch_financial_health → Dashboard.md updated within 5s
  - US3 independent test: bad credentials → STARTUP_ERROR.md + exit 1 within 5s
---

## Prompt

Generate a granular, verifiable task list for the final completion of Phase 3: Gold Tier.

Tasks must include:
1. Detection Sentinel: Code 'phase-3-gold/watchers/invoice_request_watcher.py' to monitor /Needs_Action for financial intent keywords.
2. Data Extraction Engine: Implement 'phase-3-gold/skills/extract_invoice_details.py' using regex to extract currency, amounts, and due dates from raw message metadata.
3. Automated Drafting: Implement 'phase-3-gold/skills/create_draft_invoice.py' to map extracted data to Odoo 'res.partner' and create 'Draft' invoices.
4. Approval Logic: Implement 'phase-3-gold/skills/generate_approval_request.py' to write the HITL file to /Pending_Approval.
5. Financial Dashboard: Code 'phase-3-gold/bi/fetch_financial_health.py' to query Odoo for Aged Receivables and inject the results into 'Dashboard.md'.
6. Reliability & Polish:
   - Add startup health checks to 'watchdog_loop.py' (T112).
   - Implement Odoo connection error handling/graceful degradation (T114).
   - Implement file locking in 'bank_transactions_helper.py' (T115).
   - Create '.env.example' and 'quickstart.md' (T109-T110).
7. Security Audit: Perform task T120 to sanitize all logs and verify no secrets are committed or logged.
8. Refactoring: Delete all temporary/debug files created during social media testing.

Ensure every task is specific, verifiable, and strictly restricted to the /phase-3-gold folder.

## Response snapshot

Generated 29 granular tasks across 6 phases, organized by user story. Each task has an exact file path, specific implementation instruction, and acceptance criterion. Phase structure: Phase 1 (Setup: .env.example, quickstart.md, line count audit), Phase 2 (Cleanup: 5 file deletes + log_sanitizer.py), Phase 3 (US1: extractor regex fix, fcntl locking, watcher function name fix, graceful degradation, watcher registration, approval request compliance), Phase 4 (US2: fetch_financial_health.py in bi/), Phase 5 (US3: validate_startup + STARTUP_ERROR.md), Phase 6 (security audit + smoke test + concurrent write test). 11 tasks marked parallelizable.

## Outcome

- ✅ Impact: 29 immediately-executable tasks covering all 22 FRs and 7 SCs. MVP scope is Phases 1-3 (T001-T016, 16 tasks) delivering the full US1 autonomous invoice loop. Each task is specific enough for an LLM to complete without additional context — exact function signatures, regex patterns, and file paths provided inline.
- 🧪 Tests: Each phase has a documented independent acceptance test. T028 (US1 smoke), T029 (concurrent write), T025/T026 (security audit) are the explicit verification tasks.
- 📁 Files: specs/005-phase3-gold-completion/tasks.md
- 🔁 Next prompts: `/sp.implement` to execute tasks sequentially; start with MVP scope (T001-T016)
- 🧠 Reflection: Including exact regex patterns and function signatures in task descriptions eliminates ambiguity during implementation — the implementer does not need to refer back to research.md or data-model.md for the core logic decisions.

## Evaluation notes (flywheel)

- Failure modes observed: T029 (concurrent write test) uses a Python snippet inline — this may break if Bank_Transactions.md doesn't exist yet. Should have added a pre-condition: "Ensure Bank_Transactions.md exists with at least the header row before running T029."
- Graders run and results (PASS/FAIL): Task format validation — all 29 tasks have checkbox, ID, optional [P], optional [Story], description with file path — PASS
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a T000 pre-flight that verifies Bank_Transactions.md exists and has the expected header, so T029 has a guaranteed safe baseline.
