---
id: 0002
title: Generate granular US2 invoice confirmation tasks
stage: tasks
date: 2026-02-23
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-odoo-financial-integration
branch: 004-odoo-financial-integration
user: brownie
command: sp.tasks
labels: ["odoo-integration", "task-generation", "user-story-2", "invoice-confirmation", "hitl-workflow"]
links:
  spec: specs/004-odoo-financial-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-odoo-financial-integration/tasks.md
tests:
  - None (task planning phase)
---

## Prompt

```text
Generate a granular task list for Odoo User Story 2: Invoice Confirmation (Tasks T052-T072).

Tasks must include:
1. Approval Listener: Code 'phase-3-gold/watchers/approval_listener.py' to monitor the '/AI_Employee_Vault/Approved/' folder specifically for 'INVOICE_APPROVAL_*.md' files.
2. Metadata Extraction: Implement logic to parse the Odoo Invoice ID and Task ID from the YAML front-matter of the approved file.
3. Action Execution: Integrate 'OdooClient.post_invoice()' into the workflow. When the listener detects the file, it must trigger the confirmation call to Odoo.
4. Vault State Update: After successful posting:
   - Move the file from /Approved to /Done.
   - Append the final Odoo Invoice Number (e.g., INV/2026/0002) to the file content.
   - Create a log entry in 'odoo-integration.log' capturing the transition from 'Draft' to 'Posted'.
5. Error Handling: If the 'action_post' fails in Odoo, move the file back to '/Needs_Action' with a clear 'ERROR_odoo_post_failed.md' explanation.

Ensure all tasks are restricted to the /phase-3-gold folder and maintain HITL (Human-in-the-loop) safety.
```

## Response snapshot

Generated comprehensive granular task breakdown for User Story 2 (Invoice Confirmation) expanding from original 21 tasks (T052-T072) to 57 highly detailed, implementation-ready tasks organized into 9 logical subsections:

1. **Approval Listener** (T052-T057): File system watcher with debouncing, pattern validation, and readiness checks
2. **Metadata Extraction** (T058-T064): YAML front-matter parsing with validation and error handling
3. **Action Execution** (T065-T070): Odoo invoice confirmation with health checks and verification
4. **Vault State Update** (T071-T076): File movement, content append, YAML updates with atomic writes
5. **Transaction Logging** (T077-T081): Structured audit trail with log rotation and sanitization
6. **Bank Transactions Update** (T082-T087): Status transitions with file locking
7. **Error Handling** (T088-T097): Comprehensive error scenarios (not found, invalid state, connection failures) with retry logic
8. **Workflow Integration** (T098-T102): End-to-end orchestration with rollback logic
9. **Registration and Testing** (T103-T108): Watchdog registration, startup validation, integration tests

Each task includes:
- Exact file path (phase-3-gold/watchers/, phase-3-gold/utils/, phase-3-gold/skills/)
- Specific function/method name to implement
- Clear acceptance criteria (what data to validate, what to return, what errors to handle)
- HITL safety preservation (health checks before confirmation, error routing to /Needs_Action/)

Added detailed acceptance criteria sections:
- **Manual Test Procedure**: 4-step verification process with 6 success checkpoints
- **Error Test Procedure**: Negative testing with 4 failure scenario checkpoints

All tasks conform to strict checklist format: `- [ ] T### [P?] [US2] Description with file path`

## Outcome

- ✅ Impact: Created comprehensive, immediately-implementable task breakdown for User Story 2 that maintains HITL safety principles and provides clear path from file monitoring → Odoo confirmation → vault state updates → audit logging
- 🧪 Tests: Defined integration test strategy (test_approval_workflow.py) with both success and error scenarios
- 📁 Files: Updated specs/004-odoo-financial-integration/tasks.md (Phase 4 section expanded from 21 to 57 granular tasks)
- 🔁 Next prompts: Ready for /sp.implement to execute User Story 2 tasks, or continue with User Story 3 task generation
- 🧠 Reflection: Task granularity significantly improved - each task now has single clear responsibility, specific file path, exact function signature, and defined acceptance criteria. This level of detail enables autonomous implementation without ambiguity.

## Evaluation notes (flywheel)

- Failure modes observed: None - task generation followed specification requirements precisely
- Graders run and results (PASS/FAIL): Manual review - PASS (all 5 user requirements addressed, HITL safety preserved, file paths explicit, error handling comprehensive)
- Prompt variant (if applicable): Standard /sp.tasks workflow with enhanced user requirements
- Next experiment (smallest change to try): Consider adding dependency graph visualization between tasks within User Story 2 to show parallelization opportunities (e.g., T058-T064 YAML parser can run parallel to T052-T057 approval listener development)
