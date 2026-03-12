---
id: "0002"
title: Platinum Execution Plan Generated
stage: plan
date: 2026-03-11
surface: agent
model: claude-sonnet-4-6
feature: 006-platinum-multi-model
branch: 006-platinum-multi-model
user: brownie
command: /sp.plan
labels: [plan, platinum, multi-model, brain, vault-sync, claim-by-move, cloud-vm, pm2]
links:
  spec: specs/006-platinum-multi-model/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/006-platinum-multi-model/plan.md
  - specs/006-platinum-multi-model/research.md
  - specs/006-platinum-multi-model/data-model.md
  - specs/006-platinum-multi-model/quickstart.md
  - specs/006-platinum-multi-model/contracts/brain_interface.md
  - specs/006-platinum-multi-model/contracts/claim_protocol.md
  - specs/006-platinum-multi-model/contracts/vault_sync.md
tests:
  - Constitution Check: 6/6 principles PASS
  - plan.md quality review: PASS
---

## Prompt

Generate a step-by-step execution plan for Phase 4: Platinum Tier (Always-On Cloud + Local Executive).

The plan must include:
1. Multi-Model Brain Refactoring: Steps to update 'orchestrator/brain.py' to support Groq/OpenRouter, allowing the system to switch between Claude (Local/High-IQ) and Llama-3/Groq (Cloud/High-Frequency/Free).
2. Sync Infrastructure: Instructions for setting up a private Git repository and configuring the .gitignore to ensure only Markdown files and system state are synced, keeping .env and sessions strictly local.
3. Domain Specialization: Logic to implement the 'Local-Only' vs 'Cloud-Only' mode. Define how the Cloud agent handles triage while the Local agent handles sensitive MCP executions (Odoo/Payments).
4. Coordination Protocol: Implementation of the 'Claim-by-move' rule and agent-specific /In_Progress subfolders to prevent task collisions between Cloud and Local agents.
5. Cloud Orchestration: Steps to configure the startup sequence on a Headless Ubuntu VM, including watchdog initialization and automated Git-pull cycles.
6. Platinum Verification: A "Hand-off" test scenario: Email arrives (Cloud) -> Cloud Brain drafts plan -> Git Sync -> Local User Approves -> Local Executive sends response.

All plan details must be strictly limited to the /phase-4-platinum folder and maintain the 200-line constitution limit.

## Response snapshot

Generated full Phase 4 implementation plan with 8 sequential steps, all Phase 0 and Phase 1 artifacts:

**Phase 0 — research.md**: 8 technology decisions resolved (Brain abstraction strategy, Groq SDK, vault sync transport, PM2, claim atomicity, domain routing, heartbeat protocol, cloud VM OS).

**Phase 1 — data-model.md**: 6 entities defined (ActionFile, Agent, Brain, HeartbeatFile, VaultSyncConfig, PM2EcosystemConfig) with full state machine.

**Phase 1 — contracts/**: 3 interface contracts (brain_interface.md, claim_protocol.md, vault_sync.md).

**Phase 1 — quickstart.md**: Full operator setup guide for local + cloud VM.

**plan.md — 8 implementation steps**:
1. Project scaffold (uv + deps)
2. Multi-model Brain (providers/ directory, Strategy pattern)
3. Claim-by-Move protocol (ClaimManager + heartbeat)
4. Vault sync service (vault_sync.sh + PM2 cron)
5. Domain-specialised skills (4 skills: 2 cloud, 2 local)
6. Platinum watchdog loop (domain filter + reclaim)
7. Cloud VM setup script (idempotent bash)
8. Platinum verification test (end-to-end handoff)

Constitution Check: 6/6 PASS. CLAUDE.md updated with new Platinum tech stack.

## Outcome

- ✅ Impact: Full Phase 4 architecture plan complete, ready for /sp.tasks
- 🧪 Tests: Constitution Check 6/6 PASS; test files mapped for all 8 steps
- 📁 Files: plan.md, research.md, data-model.md, quickstart.md, 3 contracts
- 🔁 Next prompts: /sp.tasks to generate implementation tasks, /sp.adr for 2 ADR candidates
- 🧠 Reflection: No NEEDS CLARIFICATION items; dependency graph defined; 2 ADR candidates surfaced for user consent.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): Constitution Check 6/6 PASS
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): run /sp.tasks and verify 200-line constraint enforced in task breakdown
