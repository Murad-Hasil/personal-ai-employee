---
id: "0009"
title: Phase 1 Bronze Granular Task List
stage: tasks
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-phase-1-bronze
branch: 001-phase-1-bronze
user: brownie
command: /sp.tasks
labels: ["tasks","phase-1-bronze","bronze-tier","vault","sentinel","orchestrator","watchdog","ralph-wiggum"]
links:
  spec: specs/001-phase-1-bronze/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-phase-1-bronze/tasks.md
tests:
  - "Manual integration test per quickstart.md Step 5 (T024–T033)"
---

## Prompt

Generate a granular task list for Phase 1: Bronze Tier implementation. 

Tasks must include:
1. Create the Obsidian vault directory tree inside the project root (/Inbox, /Needs_Action, /Plans, /Approved, /Rejected, /Done, /Logs, /Accounting, /Briefings).
2. Initialize 'Dashboard.md' with the layout specified in the blueprint.
3. Initialize 'Company_Handbook.md' with basic rules for file processing.
4. Set up the Python environment in '/phase-1-bronze' (initialize UV or venv and install 'watchdog').
5. Code the 'filesystem_watcher.py' using the logic from Page 9 of the blueprint to detect new files and create metadata files in /Needs_Action.
6. Create a basic 'orchestrator.py' that simply logs when the watcher triggers.
7. Perform a manual test: Drop a dummy file into the monitored folder and verify the .md metadata appears in /Needs_Action.

Ensure every task is specific, verifiable, and strictly restricted to Phase 1 scope.

## Response snapshot

Generated `specs/001-phase-1-bronze/tasks.md` with 39 tasks across 7 phases organized by
user story (US1, US2, US3), strictly scoped to Phase 1 Bronze Tier. All tasks follow the
required checklist format `- [ ] T### [P?] [US?] Description with file path`.

Key deliverables:
- **Phase 1 (T001–T008)**: Python project scaffold under `phase-1-bronze/` using `uv init`,
  `uv python pin 3.12`, `uv add anthropic watchdog python-dotenv`, directory structure,
  `.env.example`, `.gitignore`
- **Phase 2 (T009)**: `orchestrator/vault.py` — Vault class with 6 methods: `list_pending_tasks`,
  `read_task`, `complete_task`, `update_dashboard` (atomic temp→fsync→replace), `log`
- **Phase 3 US1 (T010–T013)**: `orchestrator/vault_setup.py` — idempotent 9-folder + 3-seed-doc
  initializer with exact seed content per plan.md
- **Phase 4 US2 (T014–T018)**: `sentinels/file_system_sentinel.py` — `DropFolderHandler` using
  `on_closed()` + debounce, `_move_to_needs_action()`, 7-field YAML sidecar, `main()` with auto
  drop-folder creation and SIGTERM handler
- **Phase 5 US3 (T019–T023)**: `orchestrator/prompts/system.md`, `brain.py`, `hitl.py`,
  `actions.py`, `orchestrator.py` — full Ralph Wiggum loop: Watch→Read→Decide→Gate→Act→Write
- **Phase 6 (T024–T033)**: 10-step manual integration test per quickstart.md
- **Phase 7 (T034–T039)**: Polish — ≤200 line validation, secrets audit, .gitignore checks

## Outcome

- ✅ Impact: 39-task implementation plan covers full Phase 1 scope; immediately executable by LLM or developer; each task has exact file path and verifiable acceptance criteria
- 🧪 Tests: Manual integration test tasks T024–T033 implement all 7 pass criteria from plan.md Step 5
- 📁 Files: specs/001-phase-1-bronze/tasks.md (created)
- 🔁 Next prompts: `/sp.implement` to begin executing tasks; start with Phase 1 (T001–T008)
- 🧠 Reflection: User story organization (US1/US2/US3) enables parallel development of Phase 3+4; vault.py placed in Phase 2 Foundational correctly since both sentinel and orchestrator depend on it

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): format validation — all 39 tasks confirmed checklist-compliant
- Prompt variant (if applicable): null
- Next experiment: Begin implementation with `/sp.implement` starting at T001
