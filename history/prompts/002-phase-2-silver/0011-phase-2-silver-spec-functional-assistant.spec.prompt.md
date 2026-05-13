---
id: "0011"
title: Phase 2 Silver Spec Functional Assistant
stage: spec
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-phase-2-silver
branch: 002-phase-2-silver
user: brownie
command: /sp.specify
labels: ["spec","phase-2-silver","gmail","hitl","mcp","email","planning-loop","approval-workflow"]
links:
  spec: specs/002-phase-2-silver/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-phase-2-silver/spec.md
  - specs/002-phase-2-silver/checklists/requirements.md
tests:
  - "Checklist validation: all 12 items pass (PASS)"
---

## Prompt

Create the technical specification for Phase 2: Silver Tier (Functional Assistant).

SCOPE:
1. Perception (Multi-Sense): Define a second Watcher (Gmail Watcher) using the 'google-api-python-client' to monitor unread 'Important' emails and create .md action files in /Needs_Action.
2. Reasoning (Planning): Define the logic for the "Planning Loop." When a task enters /Needs_Action, Claude must generate a corresponding 'PLAN_[task].md' in the /Plans folder outlining steps and necessary approvals.
3. Action (External Integration): Integrate the 'email' MCP server to allow Claude to send responses or notifications.
4. Safety (HITL Workflow): Implement the "Human-in-the-loop" protocol. Sensitive actions (sending emails) must involve Claude writing an approval request to /Pending_Approval. The Orchestrator must only trigger the MCP action when that file is moved by the user to /Approved.
5. Notification: Define a mechanism for Claude to update 'Dashboard.md' with recent activities and pending approvals.

CONSTRAINTS:
- All documentation, logic, and new scripts for this phase must be stored in the '/phase-2-silver' folder.
- Must utilize the 'Agent Skills' pattern for the email drafting and plan generation logic.
- Must respect the security rules regarding credential management defined in the blueprint.

## Response snapshot

Created branch `002-phase-2-silver` and wrote `specs/002-phase-2-silver/spec.md` with:

- **5 user stories** (P1-P5), each independently testable:
  - US1 (P1): Gmail Watcher — Important emails → `/Needs_Action/` within 90s
  - US2 (P2): Planning Loop — every task gets a `PLAN_[task].md` in `/Plans/`
  - US3 (P3): HITL Approval Gate — sensitive actions held until file moved to `/Approved/`
  - US4 (P4): Email Reply via MCP — sends only after explicit approval
  - US5 (P5): Dashboard — shows pending approvals and recent activity
- **23 functional requirements** covering Gmail Watcher, Planning Loop, HITL Workflow, Email MCP, Dashboard
- **6 new key entities**: EmailActionFile, PlanFile, ApprovalRequest, GmailCredential, ProcessedMessageRegistry, EmailSendAction
- **7 success criteria** with measurable, technology-agnostic metrics
- **8 assumptions** recorded including Gmail polling (not push), on-demand orchestrator, Phase 1 code untouched
- Checklist: all 12 quality items pass — spec ready for `/sp.plan`

Note: User's `/Pending_Approval` folder mapped to constitution's `/Needs_Action/` (approval requests queue there per Phase 1 design); `/Approved/` and `/Rejected/` folders already exist in canonical vault structure.

## Outcome

- ✅ Impact: Complete Phase 2 specification covering all 5 scope items from user description; no [NEEDS CLARIFICATION] markers needed
- 🧪 Tests: Quality checklist 12/12 items pass
- 📁 Files: specs/002-phase-2-silver/spec.md, specs/002-phase-2-silver/checklists/requirements.md
- 🔁 Next prompts: `/sp.clarify` (optional refinement) or `/sp.plan` (architecture design)
- 🧠 Reflection: HITL approval requests mapped to `/Needs_Action/` (not a new `/Pending_Approval/` folder) to stay within canonical vault structure defined in constitution

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): checklist validation — all 12 items PASS
- Prompt variant (if applicable): null
- Next experiment: Run `/sp.plan` to produce architecture decisions for Gmail OAuth, MCP email config, and Approval Watcher design
