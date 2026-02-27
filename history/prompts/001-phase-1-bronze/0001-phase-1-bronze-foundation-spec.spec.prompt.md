---
id: "0001"
title: Phase 1 Bronze Foundation Spec
stage: spec
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: 001-phase-1-bronze
branch: 001-phase-1-bronze
user: project-owner
command: /sp.specify
labels: ["spec","phase-1-bronze","vault-setup","file-watcher","ralph-wiggum-loop","watchdog"]
links:
  spec: specs/001-phase-1-bronze/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-phase-1-bronze/spec.md
  - specs/001-phase-1-bronze/checklists/requirements.md
tests:
  - none
---

## Prompt

Create the technical specification for Phase 1: Bronze Tier (Foundation).

SCOPE:
1. Initialize the Obsidian Vault folder structure as defined in the constitution (/Inbox, /Needs_Action, /Plans, /Done, etc.).
2. Create 'Dashboard.md' with placeholders for bank balance, pending messages, and active projects.
3. Create 'Company_Handbook.md' defining initial "Rules of Engagement" (e.g., how to handle files, naming conventions).
4. Define the architecture for the first "Sense": a Python-based File System Watcher (using the 'watchdog' library) that monitors a local drop folder and moves files to /Needs_Action with generated metadata.
5. Define the "Ralph Wiggum" loop exit criteria for this phase (ensuring Claude can read a task in /Needs_Action and move it to /Done).

CONSTRAINTS:
- All documentation and design files for this phase must be stored in the '/phase-1-bronze' folder.
- Follow the "Perception -> Reasoning -> Action" pattern from the blueprint.
- No external MCP actions (Email/Browser) are required for this phase.

## Response snapshot

Spec created at `specs/001-phase-1-bronze/spec.md` on branch `001-phase-1-bronze`.
Three user stories defined (P1: Vault Init, P2: File Watcher, P3: Ralph Wiggum Loop).
18 functional requirements written (FR-001 to FR-018), all testable and non-implementation-specific.
6 measurable success criteria defined (SC-001 to SC-006) including 5-second watcher SLA and
burst-handling (10 files / 2 seconds). Key entities: VaultFolder, TaskFile, MetadataSidecar,
DashboardState, LogEntry, DropFolder. Assumptions section scopes on-demand loop, local filesystem,
no HITL, manual drop. Quality checklist at `checklists/requirements.md` — all items PASS.

## Outcome

- ✅ Impact: Phase 1 Bronze spec fully defined; 3 user stories, 18 FRs, 6 SCs, all checklist items pass.
- 🧪 Tests: none (specification document, not code)
- 📁 Files: specs/001-phase-1-bronze/spec.md, specs/001-phase-1-bronze/checklists/requirements.md
- 🔁 Next prompts: /sp.plan 001-phase-1-bronze — generate architecture and implementation plan
- 🧠 Reflection: No clarifications needed; all constraints supplied by the user were sufficient.
  Idempotent vault setup (FR-005) and error-resilient loop (FR-017, FR-018) added as defensive
  requirements not in the original brief but clearly implied by the constitution.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): requirements.md checklist — all PASS
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a FR for structured logging format (JSON vs plain text) in Phase 2 planning.
