---
id: "0005"
title: Orchestration Architect Skill Created
stage: misc
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-phase-1-bronze
branch: 001-phase-1-bronze
user: project-owner
command: /sp.skill create
labels: ["skill","agent-skill","orchestration","ralph-wiggum","loop","pm2","brain","hitl","vault"]
links:
  spec: specs/001-phase-1-bronze/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - .claude/skills/orchestration_architect/SKILL.md
tests:
  - none
---

## Prompt

/sp.skill create name="orchestration_architect" description="Specializes in building the master Orchestrator.py, implementing process management via PM2/Watchdog, and engineering the Ralph Wiggum autonomous loop for multi-step task completion."

## Response snapshot

Created `.claude/skills/orchestration_architect/SKILL.md`. Defines the canonical 6-step Ralph
Wiggum loop (Watch→Read→Decide→Gate→Act→Write) with a one-task-per-iteration invariant.
Specifies full file structure (orchestrator.py, brain.py, vault.py, hitl.py, actions.py,
prompts/system.md). Documents Brain decision JSON schema, HITL gate OR-logic, vault.py
function table, action dispatcher mapping, PM2 ecosystem config, and system prompt template.
Logging standard defined. Process management covers both Phase 1 on-demand and Phase 3+
PM2 cron modes.

## Outcome

- ✅ Impact: orchestration_architect skill defined; full Ralph Wiggum loop architecture documented.
- 🧪 Tests: none (skill definition document, not code)
- 📁 Files: .claude/skills/orchestration_architect/SKILL.md
- 🔁 Next prompts: /sp.plan 001-phase-1-bronze — ready to generate full implementation plan
- 🧠 Reflection: HITL gate uses OR logic (any of 3 checks = sensitive) to be maximally safe.
  Brain response validation (malformed JSON = leave + log + exit) prevents partial execution.
  vault.py as single I/O module prevents scattered file access across the codebase.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a retry budget (max 3 attempts) for transient Claude API errors before leaving task in Needs_Action/.
