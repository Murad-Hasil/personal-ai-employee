---
id: 001
title: Odoo Financial Integration Tasks Generation
stage: tasks
date: 2026-02-22
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-odoo-financial-integration
branch: 004-odoo-financial-integration
user: brownie
command: /sp.tasks
labels: ["tasks", "odoo", "financial-integration", "gold-tier", "planning"]
links:
  spec: specs/004-odoo-financial-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-odoo-financial-integration/tasks.md
tests:
  - none
---

## Prompt

Generate a granular task list for the Odoo Financial Integration (Gold Tier).

Tasks must include:
1. Environment Configuration: Add ODOO_URL, ODOO_DB, ODOO_USER, and ODOO_PASSWORD to the .env file and ensure they are loaded by the orchestrator.
2. Odoo API Client: Create 'phase-3-gold/orchestrator/odoo_client.py' implementing an OdooClient class that handles authentication and XML-RPC communication with models 'res.partner' and 'account.move'.
3. Partner Matching Logic: Implement a function to find an Odoo 'res.partner' based on the sender's email (from Gmail metadata) or phone number (from WhatsApp metadata).
4. Draft Invoice Skill: Code the logic to create a 'Draft' invoice ('account.move' with move_type='out_invoice') when an invoice request is detected in /Needs_Action.
5. Financial HITL Workflow: Create a task to generate 'INVOICE_APPROVAL_*.md' in /Pending_Approval. The file must contain the Odoo ID and a summary of items/amounts for user review.
6. Finalize & Post: Implement the listener that detects the file in /Approved and calls the 'action_post()' method in Odoo to validate the invoice.
7. Transaction Auditing: Update the JSON audit logger to include Odoo Move IDs, Payment IDs, and API response times for all financial actions.
8. Dashboard Update: Add a "Financial Health" section to Dashboard.md that reflects the total amount of 'Open' (unpaid) invoices fetched from Odoo.

Ensure every task is specific, verifiable, and strictly restricted to the Phase 3 Gold Tier scope.

## Response snapshot

Generated comprehensive task list with 120 tasks across 8 phases:

**Phase 1: Setup (7 tasks)** - Environment configuration, .env file setup, skeleton file creation
**Phase 2: Foundational (19 tasks)** - OdooClient implementation, error handling, partner matching, logging infrastructure
**Phase 3: User Story 1 (25 tasks)** - Invoice request detection, detail extraction, draft creation, approval generation, Bank_Transactions integration
**Phase 4: User Story 2 (21 tasks)** - Invoice approval monitoring, confirmation workflow, rejection handling, error notifications
**Phase 5: User Story 3 (21 tasks)** - Payment update detection, payment recording, partial payment handling, Odoo sync
**Phase 6: Transaction Auditing (6 tasks)** - Enhanced JSON audit logging with Odoo IDs, response times, performance tracking
**Phase 7: Dashboard Integration (9 tasks)** - Financial health metrics, open invoices calculation, dashboard updates
**Phase 8: Polish & Production (12 tasks)** - Documentation, validation, security audit, troubleshooting guides

All tasks follow strict checklist format: `- [ ] [TaskID] [P?] [Story?] Description with file path`

Tasks organized by user story for independent implementation and testing. Each user story can be delivered as an MVP increment. 26 parallelizable tasks identified across all phases.

## Outcome

- ✅ Impact: Created 120 granular, executable tasks for Odoo Financial Integration feature with clear dependencies and parallel opportunities
- 🧪 Tests: No test tasks included (not requested in specification)
- 📁 Files: specs/004-odoo-financial-integration/tasks.md (1 file created)
- 🔁 Next prompts: /sp.implement to begin task execution, starting with Setup and Foundational phases
- 🧠 Reflection: Task breakdown successfully mapped user requirements to implementation steps. All 8 user-specified requirements covered: (1) env config T001-T002, (2) OdooClient T008-T017, (3) partner matching T022-T024, (4) draft invoice T034-T039, (5) HITL workflow T040-T044, (6) finalize/post T055-T060, (7) audit logging T094-T099, (8) dashboard T100-T108. Foundational phase properly gates user story work to prevent premature implementation.

## Evaluation notes (flywheel)

- Failure modes observed: None - plan.md and spec.md were complete with clear user stories and priorities
- Graders run and results (PASS/FAIL): Format validation PASS (all tasks follow checkbox format with IDs), Organization validation PASS (tasks grouped by user story), Completeness validation PASS (all spec requirements mapped to tasks)
- Prompt variant (if applicable): Standard /sp.tasks template execution
- Next experiment (smallest change to try): Execute /sp.implement to validate task granularity is appropriate for LLM execution without additional context
