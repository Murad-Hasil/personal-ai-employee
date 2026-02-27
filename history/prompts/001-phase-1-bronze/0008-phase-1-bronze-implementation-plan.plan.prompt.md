---
id: "0008"
title: "Phase 1 Bronze Implementation Plan"
stage: plan
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-phase-1-bronze
branch: 001-phase-1-bronze
user: brownie
command: /sp.plan
labels: ["plan","phase-1","bronze","vault","sentinel","orchestrator","ralph-wiggum"]
links:
  spec: specs/001-phase-1-bronze/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-phase-1-bronze/plan.md
  - specs/001-phase-1-bronze/research.md
  - specs/001-phase-1-bronze/data-model.md
  - specs/001-phase-1-bronze/contracts/file-contracts.md
  - specs/001-phase-1-bronze/quickstart.md
tests:
  - "None (plan stage — no code written yet)"
---

## Prompt

/sp.plan

Generate a step-by-step execution plan for Phase 1 Bronze Tier of the Personal AI Employee project.

Requirements:
- Vault initialization (idempotent vault_setup.py)
- File System Sentinel (watchdog-based drop folder monitor)
- Orchestrator (Ralph Wiggum loop: Watch→Read→Decide→Gate→Act→Write)
- Brain (Claude API wrapper with non-streaming client.messages.create())
- Vault I/O module (vault.py)
- Dashboard.md atomic write
- Log files (watcher.log, loop.log, append-only)
- Loop verification guide (quickstart.md)

## Response snapshot

Completed all Phase 0 and Phase 1 design artifacts:

**Phase 0 (Research)**:
- Decision 1: `uv` as Python package manager (10–100× faster than pip, Rust implementation)
- Decision 2: `on_closed()` + 1-second debounce dict (guarantees file fully written on Linux/inotify)
- Decision 3: YAML front-matter `.meta.md` sidecars (native Obsidian indexing)
- Decision 4: Non-streaming `client.messages.create()` with `claude-sonnet-4-5-20250929`
- Decision 5: Atomic Dashboard write — `tempfile.mkstemp()` → `os.fsync()` → `os.replace()`

**Phase 1 Design Artifacts**:
- `data-model.md`: 7 entities (VaultFolder, TaskFile, MetadataSidecar, DashboardState, LogEntry, DropFolder, BrainDecision) + state machine
- `contracts/file-contracts.md`: 5 file-based contracts (Drop→Needs_Action, Orchestrator→Brain, Orchestrator→Done/, Orchestrator→Dashboard.md, Logs)
- `quickstart.md`: 6-step end-to-end verification guide (env setup → vault init → sentinel → drop test → loop run → log verify)

**plan.md** — Full project structure:
```
phase-1-bronze/
├── .env.example
├── pyproject.toml
├── .python-version
├── orchestrator/
│   ├── orchestrator.py      ← Ralph Wiggum loop
│   ├── brain.py             ← Claude API wrapper
│   ├── vault.py             ← all vault I/O
│   ├── vault_setup.py       ← idempotent vault init
│   ├── hitl.py              ← Phase 1 stub (always False)
│   ├── actions.py           ← move_to_done dispatcher
│   └── prompts/system.md    ← Brain system prompt
└── sentinels/
    └── file_system_sentinel.py  ← watchdog drop folder monitor
```

Constitution Check: ALL 6 GATES PASS.

## Outcome

- ✅ Impact: Full Phase 1 Bronze implementation plan produced with all design artifacts (research, data model, contracts, quickstart, plan)
- 🧪 Tests: No tests at plan stage — acceptance criteria defined in quickstart.md (6 verification steps)
- 📁 Files: 5 new files created: plan.md, research.md, data-model.md, contracts/file-contracts.md, quickstart.md
- 🔁 Next prompts: `/sp.tasks` — generate specs/001-phase-1-bronze/tasks.md from completed plan
- 🧠 Reflection: All 5 technical unknowns resolved in Phase 0 before plan was written. Constitution Check gates all passed. Plan follows the Brain→Memory→Senses architecture exactly. Ralph Wiggum loop pseudocode is complete and matches contracts.

## Evaluation notes (flywheel)

- Failure modes observed: None — research subagent resolved all unknowns cleanly before plan was authored
- Graders run and results (PASS/FAIL): Constitution Check PASS (all 6 principles verified inline in plan.md)
- Prompt variant (if applicable): null
- Next experiment: Run /sp.tasks to generate dependency-ordered implementation tasks with red/green test cases
