---
id: "0003"
title: Platinum Task List Generated
stage: tasks
date: 2026-03-11
surface: agent
model: claude-sonnet-4-6
feature: 006-platinum-multi-model
branch: 006-platinum-multi-model
user: brownie
command: /sp.tasks
labels: [tasks, platinum, multi-model, brain, vault-sync, claim-by-move, domain-manager, cloud-vm]
links:
  spec: specs/006-platinum-multi-model/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/006-platinum-multi-model/tasks.md
tests:
  - Format validation: all 49 tasks follow checkbox + ID + optional labels + file path format
---

## Prompt

Generate a granular, verifiable task list for Phase 4: Platinum Tier (Always-On Cloud + Local Executive).

Tasks must include:
1. Multi-Model Brain Engine: Refactor 'orchestrator/brain.py' (or create a wrapper in /phase-4-platinum) to support the Groq SDK. Add an LLM_PROVIDER toggle in .env to switch between 'anthropic' and 'groq'.
2. Git Sync Infrastructure: Create a 'sync_vault.sh' script to handle automated Git add/commit/push/pull cycles for the Obsidian vault, ensuring .gitignore strictly blocks all .env and session folders.
3. Domain Manager: Implement 'phase-4-platinum/domain_manager.py' to restrict the Cloud agent's permissions (disabling Odoo/WhatsApp/Social execution) and the Local agent's permissions (focusing on execution only).
4. Collision Prevention: Implement the 'Claim-by-move' logic. Tasks in /Needs_Action must be moved to '/phase-4-platinum/in_progress/[agent_id]/' before processing to prevent double-execution.
5. Cloud Orchestrator: Build a lightweight 'cloud_main.py' that runs the Watchdog and Sentinels specifically optimized for a headless server environment.
6. Local Executive: Configure the local 'watchdog.py' to prioritize monitoring the '/Approved' folder and executing Odoo/Social/Email actions synced from the cloud.
7. Platinum Test Cycle: Verify the end-to-end handoff: Simulated Email (Cloud/Groq) -> Plan generated (Synced) -> User Approval (Local/Obsidian) -> Execution (Local/Claude).

## Response snapshot

Generated `specs/006-platinum-multi-model/tasks.md` with 49 tasks across 9 phases:

- Phase 1 (Setup): T001–T008 — scaffold, uv init, .env templates, conftest, log_sanitizer
- Phase 2 (Foundational): T009–T015 — BaseProvider, frontmatter_utils, package __init__ files
- Phase 3 (US1 Brain): T016–T022 — AnthropicProvider, GroqProvider, OpenRouterProvider, Brain class, tests
- Phase 4 (US2 Cloud VM): T023–T027 — startup_validator, PM2 ecosystem configs, setup_vm.sh, watchdog_loop
- Phase 5 (US3 Vault Sync): T028–T031 — .gitignore.vault, init_vault_sync.sh, vault_sync.sh, test
- Phase 6 (US4 Domain Skills): T032–T037 — DomainManager, 4 skill files, watchdog integration
- Phase 7 (US5 Claim Protocol): T038–T041 — ClaimManager, HeartbeatThread, watchdog update, tests
- Phase 8 (Verification): T042–T045 — test_handoff.py, quickstart_validation.sh, gitignore, README
- Phase 9 (Polish): T046–T049 — 200-line review, CLAUDE.md, env security check, smoke test

## Outcome

- ✅ Impact: 49 granular tasks ready for /sp.implement; covers all 7 user requirements from input
- 🧪 Tests: test_brain.py (5 tests), test_claim_manager.py (6 tests), test_vault_sync.py, test_handoff.py
- 📁 Files: specs/006-platinum-multi-model/tasks.md
- 🔁 Next prompts: /sp.implement to execute tasks sequentially
- 🧠 Reflection: MVP is US1 (Brain toggle) — achievable in Phase 1+2+3 without VM or sync infrastructure.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): format validation PASS (all 49 tasks have ID + checkbox + file path)
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): run /sp.implement T001-T022 (MVP scope: Brain engine)
