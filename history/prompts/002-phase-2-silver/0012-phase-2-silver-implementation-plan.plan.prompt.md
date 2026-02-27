---
id: "0012"
title: Phase 2 Silver Implementation Plan
stage: plan
date: 2026-02-20
surface: agent
model: claude-sonnet-4-5-20250929
feature: 002-phase-2-silver
branch: 002-phase-2-silver
user: project-owner
command: /sp.plan
labels: ["phase-2", "silver", "planning", "gmail", "hitl", "orchestrator"]
links:
  spec: specs/002-phase-2-silver/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-phase-2-silver/plan.md
  - specs/002-phase-2-silver/research.md
  - specs/002-phase-2-silver/data-model.md
  - specs/002-phase-2-silver/quickstart.md
  - specs/002-phase-2-silver/contracts/file-contracts.md
tests:
  - none (planning phase — tests defined in quickstart.md)
---

## Prompt

/sp.plan (continued from previous context session after token limit was hit)
Execute the implementation planning workflow for Phase 2: Silver Tier (Functional Assistant).
Generate research.md, data-model.md, contracts/, quickstart.md, and fill plan.md with full
architecture decisions.

## Response snapshot

Generated all Phase 0 and Phase 1 planning artifacts for Phase 2:

**research.md** — 8 architectural decisions resolved:
1. Gmail API Auth: `google-api-python-client` + `InstalledAppFlow` + persisted token.json
2. Gmail query filter: `label:important is:unread`
3. Deduplication: append-only `gmail-processed.log` loaded into Python `set` at startup
4. MCP email tool: Claude tool-use API (in-process function), not external MCP server
5. Approval Watcher: second watchdog Observer on `/Approved/` + `/Rejected/`
6. Planning skill: `planner.py` module with distinct system prompt, writes `PLAN_*.md`
7. Project structure: parallel to `phase-1-bronze/` under `phase-2-silver/`
8. Security fix: `gcp-oauth.keys.json` must be gitignored (existing file found in project root)

**data-model.md** — 6 entities: EmailActionFile, PlanFile, ApprovalRequest, GmailCredential,
ProcessedMessageRegistry, EmailSendAction. Full state machine diagram included.

**contracts/file-contracts.md** — 7 contracts: poll_gmail(), generate_plan(), is_sensitive(),
write_approval_request(), ApprovalHandler, send_email_reply(), extended Vault methods.
Claude tool registration schema for send_email included.

**quickstart.md** — 3 manual test scenarios: email→plan→approval→send, deduplication,
rejection. Troubleshooting table. One-time OAuth setup instructions.

**plan.md** — Full implementation plan with:
- Constitution Check: 5/6 PASS, 1 ACTION REQUIRED (gitignore gcp-oauth.keys.json)
- 4 key ADRs: tool-use vs MCP process, planning before action, signal file IPC, dedup registry
- 8-phase implementation roadmap for /sp.tasks
- Risk analysis (token expiry, unbounded log, plan race condition)

## Outcome

- ✅ Impact: Phase 2 architecture fully documented; ready for /sp.tasks to generate task list
- 🧪 Tests: Test scenarios defined in quickstart.md (3 manual scenarios)
- 📁 Files: 5 new files created under specs/002-phase-2-silver/
- 🔁 Next prompts: /sp.tasks to generate Phase 2 task list; fix gcp-oauth.keys.json gitignore
- 🧠 Reflection: gcp-oauth.keys.json already existed in project root (user pre-provisioned GCP) — flagged as security action item. MCP tool-use pattern chosen over external server for Phase 2 simplicity.

## Evaluation notes (flywheel)

- Failure modes observed: Research agents (background Task agents) timed out; resolved by using existing project context (mcp-tool-registry.md, gcp-oauth.keys.json discovery) directly.
- Graders run and results (PASS/FAIL): Constitution Check — CONDITIONAL PASS (Principle III action required)
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): Run /sp.tasks immediately after fixing gitignore
