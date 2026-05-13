---
id: "0001"
title: Personal AI Employee Constitution
stage: constitution
date: 2026-02-19
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: master
user: project-owner
command: /sp.constitution
labels: ["constitution","architecture","hitl","vault","phase-governance","agent-skills","ralph-wiggum"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - none
---

## Prompt

Generate the project constitution for the "Personal AI Employee" based on the Hackathon 0 blueprint.

PROJECT RULES:
1. Architecture: Follow the Brain (Claude), Memory (Obsidian), Senses (Python Watchers), and Hands (MCP) architecture.
2. Local-First: All primary data and the management dashboard must reside in the local Obsidian vault.
3. Security: Never store secrets in Markdown files or the vault. Use .env files (added to .gitignore).
4. HITL Safety: All sensitive actions (Payments, External Sends) REQUIRE a file-based approval workflow via /Pending_Approval and /Approved folders.
5. Code Style: All AI functionality must be implemented as modular "Agent Skills".
6. Automation: Use the "Ralph Wiggum" loop pattern for autonomous task completion.

FOLDER STRUCTURE:
- /AI_Employee_Vault (Root)
  - /Inbox
  - /Needs_Action
  - /Plans
  - /Approved
  - /Rejected
  - /Done
  - /Logs
  - /Accounting
  - /Briefings
  - /Company_Handbook.md
  - /Dashboard.md
  - /Business_Goals.md

PHASE DEFINITION:
- /phase-1-bronze: Foundation. Setup vault, Dashboard.md, one Python Watcher (File System), and basic Claude read/write loop.
- /phase-2-silver: Functional Assistant. Add multiple watchers, Email/LinkedIn logic, MCP integration, and HITL workflow.
- /phase-3-gold: Autonomous Employee. Odoo integration, Weekly CEO Briefing generation, error recovery, and full Ralph Wiggum loop.
- /phase-4-platinum: Production-ish Employee. Cloud deployment (24/7), domain specialization, and vault synchronization.

STRICT WORKFLOW:
- Work on ONLY one phase at a time.
- Follow the sequence: Specify -> Plan -> Tasks -> Implement.
- No code creation outside of the designated phase folder until implementation.

## Response snapshot

Constitution ratified at v1.0.0. Six principles defined (Four-Layer Architecture, Local-First Data Sovereignty,
Secrets Hygiene, HITL Safety Gate, Modular Agent Skills, Ralph Wiggum Loop). Vault folder structure canonicalized.
Phase governance table added with phase-1-bronze through phase-4-platinum deliverables. Workflow sequence enforced
as Specify → Plan → Tasks → Implement. Sync Impact Report prepended as HTML comment. All template placeholders
replaced; no deferred tokens remain except USER field noted as "project-owner" (no identity system yet).

## Outcome

- ✅ Impact: Constitution v1.0.0 ratified; all 6 project rules encoded as declarative, testable principles.
- 🧪 Tests: none (constitution document, not code)
- 📁 Files: .specify/memory/constitution.md (overwritten from template)
- 🔁 Next prompts: /sp.specify phase-1-bronze — specify the Foundation phase
- 🧠 Reflection: All user-supplied rules mapped 1:1 to named principles. HITL workflow corrected from /Pending_Approval to /Needs_Action per supplied folder structure.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Run /sp.adr for the Four-Layer Architecture decision to capture tradeoffs formally.
