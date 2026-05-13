---
id: "0013"
title: Phase 2 Silver Granular Task List
stage: tasks
date: 2026-02-20
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-phase-2-silver
branch: 002-phase-2-silver
user: project-owner
command: /sp.tasks
labels: ["phase-2", "silver", "tasks", "gmail", "hitl", "orchestrator", "planning"]
links:
  spec: specs/002-phase-2-silver/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-phase-2-silver/tasks.md
tests:
  - none (tasks phase — integration scenarios defined in tasks T031-T042)
---

## Prompt

Generate a granular task list for Phase 2: Silver Tier (Functional Assistant).

Tasks must include:
1. Setup Gmail Perception: Code 'phase-2-silver/sentinels/gmail_watcher.py' using the blueprint's GmailWatcher pattern to poll for unread/important emails and create .md action files.
2. Develop Planning Skill: Create an Agent Skill that instructs Claude to generate a 'PLAN_[task_id].md' in the /Plans folder whenever a new item is detected in /Needs_Action.
3. Build HITL Approved Watcher: Create a logic in the orchestrator that monitors the '/Approved' folder for moved Markdown files.
4. Action Integration (Email): Code the connection between the '/Approved' file data and the 'email-mcp' send_email command.
5. Dashboard Auto-Update: Create a task to update 'Dashboard.md' with a list of the 5 most recent activities and a count of files in '/Pending_Approval'.
6. Error Handling: Add logic to move failed actions or unparseable emails to a '/Logs/Errors' folder for manual review.

Ensure every task is specific, verifiable, and strictly restricted to Phase 2 scope in the /phase-2-silver folder.

## Response snapshot

Generated `specs/002-phase-2-silver/tasks.md` with 42 tasks across 8 phases:

- Phase 1 Setup (T001-T010): uv init, deps, gitignore with credential files, dir structure. Security fix T001 (gitignore gcp-oauth.keys.json) is first task.
- Phase 2 Foundational (T011-T013): Extended vault.py with 4 new Phase 2 methods; vault_setup.py; run_orchestrator.py.
- Phase 3 US1 Gmail Watcher (T014-T018): system+planner prompts, gmail_watcher_sentinel.py with OAuth2 + polling + dedup + sidecar creation; gmail_watcher.py entry point.
- Phase 4 US2 Planning (T019-T020): planner.py with generate_plan(); integration into orchestrator between READ and DECIDE.
- Phase 5 US3 HITL Gate (T021-T024): hitl.py with is_sensitive() + write_approval_request(); approval_watcher_sentinel.py; approval_watcher.py; HITL integration in orchestrator.
- Phase 6 US4 Email Send (T025-T028): gmail_tool.py; brain.py with Claude tool-use; actions.py dispatcher; approval signal processing.
- Phase 7 US5 Dashboard (T029-T030): update_dashboard_v2() + WRITE step integration.
- Phase 8 Polish (T031-T042): end-to-end test, dedup, rejection, secret scan, line count, DRY_RUN, gitignore verification.

## Outcome

- ✅ Impact: 42 specific, verifiable tasks ready for /sp.implement; each has exact file paths and function signatures
- 🧪 Tests: Integration scenarios T031-T042 cover all 5 user stories end-to-end
- 📁 Files: specs/002-phase-2-silver/tasks.md
- 🔁 Next prompts: /sp.implement to execute all tasks
- 🧠 Reflection: Critical path is sequential (US3 HITL must precede US4 email send per constitution). MVP cutoff after T018 (US1 Gmail Watcher provides immediate standalone value).

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): Format validation — all 42 tasks follow checklist format with IDs, story labels, and file paths
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): /sp.implement starting from T001
