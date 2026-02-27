---
id: "0003"
title: Perception Engineer Skill Created
stage: misc
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-phase-1-bronze
branch: 001-phase-1-bronze
user: project-owner
command: /sp.skill create
labels: ["skill","agent-skill","perception","sentinel","watchdog","playwright","gmail","watcher"]
links:
  spec: specs/001-phase-1-bronze/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - .claude/skills/perception_engineer/SKILL.md
tests:
  - none
---

## Prompt

/sp.skill create name="perception_engineer" description="Specializes in developing lightweight Python Sentinel scripts (Watchers) using libraries like watchdog, playwright, and google-api-python-client to monitor external triggers and generate Markdown action files."

## Response snapshot

Created `.claude/skills/perception_engineer/SKILL.md` — Claude Code skill (YAML frontmatter +
Markdown). Defines the Sentinel Contract: Observe → Translate → Drop. Covers 3 Sentinel types:
File System (watchdog), Browser (playwright), Gmail (google-api-python-client). Each type
includes a sample action file format with YAML front-matter for Needs_Action/ consumption.
Defines naming convention, logging standard, env var table, and hard constraints (≤200 lines,
no Brain imports, SIGTERM handling, uv for deps). Correctly placed at .claude/skills/.

## Outcome

- ✅ Impact: perception_engineer skill defined; covers all 3 Sentinel types across Phases 1-2.
- 🧪 Tests: none (skill definition document, not code)
- 📁 Files: .claude/skills/perception_engineer/SKILL.md
- 🔁 Next prompts: /sp.plan 001-phase-1-bronze — plan will invoke this skill for the File System Sentinel
- 🧠 Reflection: Sentinel Contract (Observe→Translate→Drop) explicitly encodes the constitutional
  rule that Senses MUST NOT make decisions. Gmail Sentinel scoped to Phase 2 but defined now
  to avoid future rework.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a `linkedin_sentinel` sub-section once Phase 2 scope is confirmed.
