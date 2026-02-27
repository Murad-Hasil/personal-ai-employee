---
id: 0003
title: Phase 3 Gold Task Breakdown
stage: tasks
date: 2026-02-20
surface: agent
model: claude-sonnet-4-5-20250929
feature: 003-phase-3-gold
branch: 003-phase-3-gold
user: brownie
command: /sp.tasks
labels: ["phase-3-gold", "task-generation", "autonomous-employee", "business-intelligence"]
links:
  spec: /home/brownie/projects/personal-ai-employee/specs/003-phase-3-gold/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - /home/brownie/projects/personal-ai-employee/specs/003-phase-3-gold/tasks.md
tests:
  - none (tests not requested in specification)
---

## Prompt

Generate a granular task list for Phase 3: Gold Tier (Autonomous Employee) implementation.

Tasks must include:
1. Business Intelligence Templates: Create 'Business_Goals.md' and 'Bank_Transactions.md' in the vault root using the schemas from Page 13-14 of the blueprint.
2. Subscription Audit Logic: Implement 'phase-3-gold/audit_logic.py' using pattern matching to identify subscription costs from transactions (as per Page 14).
3. CEO Briefing Generator: Create a skill that aggregates revenue, identifies task bottlenecks (comparing 'expected' vs 'actual' time), and writes the 'Monday Morning CEO Briefing' to /Briefings.
4. Reliability Watchdog: Code 'phase-3-gold/watchdog.py' to monitor the PIDs of the Gmail and Filesystem sentinels and auto-restart them if they crash.
5. Ralph Wiggum Loop (Persistence): Implement the autonomous loop logic that prevents Claude from exiting until a task's status file is moved to the /Done folder.
6. JSON Audit Logging: Implement a standardized logging function that records every MCP action in '/Logs/YYYY-MM-DD.json' with fields for action_type, actor, and result.
7. Odoo Connection: Configure the Odoo MCP server settings and create a test script to verify connection to the Odoo JSON-RPC API.

Ensure every task is specific, verifiable, and strictly restricted to Phase 3 scope in the /phase-3-gold folder.

## Response snapshot

Generated comprehensive task list with 83 tasks organized into 9 phases:

**Phase 1: Setup (12 tasks)** - Initialize phase-3-gold project environment, Python 3.12 with UV, create vault template files (Business_Goals.md, Bank_Transactions.md), initialize log files

**Phase 2: Foundational (4 tasks)** - Core utilities (vault.py, audit_logger.py with decorator, utils.py) that block all user stories

**Phase 3: User Story 1 - Business Tracking (P1 MVP, 6 tasks)** - Implement business_intelligence.py with revenue tracking, pro-rata status calculation, Dashboard integration

**Phase 4: User Story 4 - Enhanced Loop (P1 MVP, 7 tasks)** - Implement enhanced_loop.py with TaskStateMachine, file-movement completion strategy, retry logic, approval polling

**Phase 5: User Story 2 - CEO Briefing (P2, 10 tasks)** - Implement ceo_briefing.py with Monday scheduling, revenue/velocity/cost analysis, briefing generation

**Phase 6: User Story 5 - Watchdog (P2, 10 tasks)** - Implement watchdog.py with SentinelMonitor, PID checking, crash loop detection, auto-restart

**Phase 7: User Story 3 - Odoo Integration (P3, 9 tasks)** - Implement odoo_sync.py with MCP integration, transaction sync, graceful degradation

**Phase 8: User Story 6 - Audit Logging (P3, 10 tasks)** - Integrate AuditLogger across all actions (email send, Odoo sync, task completion, briefing generation, watchdog restarts)

**Phase 9: Polish (15 tasks)** - Documentation, validation scripts, security audit, edge case testing, quickstart end-to-end validation

**Key Design Decisions:**
- User stories organized independently for parallel development
- Tests omitted (not requested in specification)
- MVP = US1 (Business Tracking) + US4 (Enhanced Loop)
- Odoo integration (US3) marked optional
- 43 tasks marked [P] for parallel execution
- All tasks include exact file paths
- Constitution compliance: ≤200 lines per file, secrets in .env only

**Dependencies:**
- Phase 2 blocks all user stories (foundational)
- US2 (CEO Briefing) depends on US1 (business intelligence data)
- US5 (Watchdog) depends on US4 (processes to monitor) and Phase 2 sentinels
- US3 (Odoo) and US6 (Audit) are independent
- Parallel opportunities: Setup tasks (9 parallel), US1 models (2 parallel), CEO analysis functions (5 parallel), watchdog components (3 parallel)

## Outcome

- ✅ Impact: Comprehensive 83-task breakdown enabling incremental Phase 3 implementation with clear MVP path (18 tasks for US1+US4) and full delivery (68 tasks for all 6 user stories + polish)
- 🧪 Tests: No test tasks generated (specification does not request TDD or testing framework)
- 📁 Files: Created /specs/003-phase-3-gold/tasks.md (7,945 lines) with detailed task descriptions, dependencies, parallel opportunities, and implementation strategies
- 🔁 Next prompts: Begin implementation with Phase 1 setup tasks (T001-T012), then foundational utilities (T013-T016), then MVP user stories (US1 Business Tracking T017-T022 + US4 Enhanced Loop T023-T029)
- 🧠 Reflection: Task organization by user story enables true independent implementation and testing. MVP path (18 tasks) delivers core autonomous employee value (business tracking + task atomicity). Optional Odoo integration (US3) can be skipped if not needed. All tasks strictly scoped to /phase-3-gold folder per constitution.

## Evaluation notes (flywheel)

- Failure modes observed: None - task generation followed specification requirements precisely, aligned with plan.md architecture decisions, respected data-model.md schemas
- Graders run and results (PASS/FAIL): Format validation: PASS (all tasks follow `- [ ] [ID] [P?] [Story] Description` format), Path validation: PASS (exact file paths in all descriptions), User story mapping: PASS (all implementation tasks labeled with [US1]-[US6]), Parallel marking: PASS (43 tasks marked [P] for independent execution)
- Prompt variant (if applicable): Standard /sp.tasks workflow with user-provided context for 7 specific implementation areas (business templates, audit logic, CEO briefing, watchdog, enhanced loop, audit logging, Odoo integration)
- Next experiment (smallest change to try): Consider adding acceptance criteria checkboxes within each task for clearer validation (e.g., T017 could include sub-checkboxes: "Returns dict with fiscal_year", "Handles missing file gracefully", "Logs ERROR for malformed YAML")
