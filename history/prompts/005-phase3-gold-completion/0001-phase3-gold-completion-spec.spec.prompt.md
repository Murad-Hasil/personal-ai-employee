---
id: "0001"
title: Phase 3 Gold Tier final completion spec
stage: spec
date: 2026-02-28
surface: agent
model: claude-sonnet-4-6
feature: 005-phase3-gold-completion
branch: 005-phase3-gold-completion
user: Murad Hasil
command: /sp.specify
labels: ["phase3-gold", "odoo", "invoice", "financial-health", "startup-validation", "file-locking", "cleanup", "spec"]
links:
  spec: specs/005-phase3-gold-completion/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-phase3-gold-completion/spec.md
  - specs/005-phase3-gold-completion/checklists/requirements.md
tests:
  - Spec quality checklist: all items pass
---

## Prompt

Create the technical specification for the final completion of Phase 3: Gold Tier (Autonomous Employee).

SCOPE:
1. Perception (US1: Detection): Implement 'invoice_request_watcher.py' to monitor /Needs_Action for keywords. Integrate 'extract_invoice_details.py' (Regex engine) to pull amounts, dates, and names from messages.
2. Financial Logic (US1: Drafting): Implement 'create_draft_invoice.py' to perform Odoo partner lookups and create draft invoices. Implement 'generate_approval_request.py' to create the HITL file in /Pending_Approval.
3. Financial Health (Phase 7): Implement 'fetch_financial_health.py' to aggregate Odoo data (unpaid totals, open invoices) and update 'Dashboard.md'.
4. Polish & Security (Phase 8):
   - Implement startup validation in 'watchdog_loop.py' to ensure Odoo and Vault are ready.
   - Implement graceful degradation (Odoo offline handling).
   - Implement file locking in 'bank_transactions_helper.py' for concurrency safety.
   - Final security audit to ensure no credentials exist in logs.
5. Cleanup: Refactor and remove all temporary testing files as identified in the previous session.

CONSTRAINTS:
- Use 'uv' for all Python dependency management.
- All code must strictly follow the 200-line constitution limit (modularize if necessary).
- All new files must reside in the designated '/phase-3-gold' subdirectories.

## Response snapshot

Created branch `005-phase3-gold-completion` and spec at `specs/005-phase3-gold-completion/spec.md`. Investigated existing infrastructure first: found US1 skill files exist but are broken (client name extraction returns None, `add_transaction_entry` function name mismatch, `invoice_request_watcher` not registered in orchestrator, files exceed 200-line limit). `fetch_financial_health.py` does not exist. Wrote comprehensive spec covering 3 user stories (P1: US1 fix, P2: Phase 7 dashboard, P3: Phase 8 polish) plus cleanup scope with 22 functional requirements and 7 measurable success criteria.

## Outcome

- ✅ Impact: Full feature specification produced covering all 40 remaining tasks: US1 invoice detection/drafting fix, Phase 7 financial health dashboard, Phase 8 startup validation/graceful degradation/file locking/security audit, and cleanup of stale test files and directories. Spec is grounded in actual broken state discovered via smoke testing the existing codebase.
- 🧪 Tests: Spec quality checklist — all 16 items pass
- 📁 Files: specs/005-phase3-gold-completion/spec.md, specs/005-phase3-gold-completion/checklists/requirements.md
- 🔁 Next prompts: `/sp.plan` to generate architecture decisions and implementation approach; then `/sp.tasks` to break into testable tasks; then `/sp.implement` to execute
- 🧠 Reflection: Pre-spec investigation was critical — running smoke tests against existing code revealed the actual broken state (client_name returns None, wrong function name) vs. the assumed state from code review alone. This prevented writing a spec against a false baseline.

## Evaluation notes (flywheel)

- Failure modes observed: Spec session was interrupted by context compaction before checklist and PHR were created; workflow had to be resumed in new session. Consider writing checklist immediately after spec rather than at the end.
- Graders run and results (PASS/FAIL): Quality checklist — all 16 items PASS
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Run `/sp.plan` immediately after spec validation to capture architectural decisions while investigation context is fresh.
