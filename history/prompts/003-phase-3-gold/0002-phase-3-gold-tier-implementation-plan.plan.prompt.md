---
id: "0002"
title: Phase 3 Gold Tier Implementation Plan
stage: plan
date: 2026-02-20
surface: agent
model: claude-sonnet-4-5-20250929
feature: 003-phase-3-gold
branch: 003-phase-3-gold
user: brownie
command: /sp.plan
labels: ["plan","phase-3","gold-tier","architecture","design","research"]
links:
  spec: specs/003-phase-3-gold/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-phase-3-gold/plan.md
  - specs/003-phase-3-gold/research.md
  - specs/003-phase-3-gold/data-model.md
  - specs/003-phase-3-gold/quickstart.md
  - specs/003-phase-3-gold/contracts/file-schemas.md
  - specs/003-phase-3-gold/contracts/module-interfaces.md
tests:
  - Constitution Check: All 6 gates passed
  - Design validation: 10 technical decisions documented
  - File schemas: 7 contracts defined
---

## Prompt

Generate a step-by-step execution plan for Phase 3: Gold Tier based on the approved specification.

The plan must include:
1. Business Handover Implementation: Steps to create 'Business_Goals.md' and 'Bank_Transactions.md' templates and the Python logic to parse them for revenue tracking.
2. Reporting Engine: Logic for the "Monday Morning CEO Briefing" generator, including pattern matching for subscription audits (as seen in audit_logic.py, Page 14).
3. Reliability Layer: A sequence to build 'phase-3-gold/watchdog.py' to monitor the PIDs of the Gmail and Filesystem watchers and restart them on failure.
4. Persistence (Ralph Wiggum): Implementation details for the "Stop Hook" pattern that keeps Claude iterating on a task until the file is moved to /Done.
5. Odoo Integration: Steps to configure the Odoo MCP and map vault accounting data to Odoo JSON-RPC calls.
6. Audit Logging: A standardized format for logging every 'action_type', 'actor', and 'approval_status' into the /Logs directory.

All plan details must be strictly limited to the /phase-3-gold folder.

## Response snapshot

Created comprehensive Phase 3 implementation plan with:

**Phase 0 Research** (research.md):
- 10 research tasks (R1-R10) resolving all technical unknowns
- Decisions: YAML front-matter schemas, pro-rata revenue calculation, time-window briefing scheduling, metadata-based duration tracking, token counter decorator, odoo-mcp integration, state machine loop, PID file monitoring, JSON Lines audit format, briefing Markdown schema

**Phase 1 Design** (data-model.md, contracts/, quickstart.md):
- 5 new entities: Business Goals, Revenue Transaction, CEO Briefing, Watchdog State, Audit Log Entry
- 2 extended entities: Task Metadata (duration tracking), Claude Usage Log
- File schema contracts for all vault files
- Module interface contracts for 6 new Python modules
- 30-minute quickstart guide with verification tests

**Phase 2 Plan** (plan.md):
- 7 implementation phases (Setup → Audit Logging)
- 9 design decisions with rationale and trade-offs
- Architecture diagrams: system overview, data flows (4 diagrams)
- 5 risk analyses with mitigations
- Performance considerations: CEO briefing <30s, revenue <1s, watchdog <5s
- Security analysis: secrets hygiene, HITL preservation, audit integrity
- Testing strategy: unit tests + 6 integration test scenarios
- Rollout strategy: dev → staging → production with rollback plan
- 10 success criteria validation

**Constitution Check**: ✅ ALL 6 GATES PASSED
- Four-Layer Architecture preserved
- Local-First Data Sovereignty maintained
- Secrets Hygiene validated (no credentials in code)
- HITL Safety Gate preserved (no bypass)
- Modular Agent Skills (6 new modules, all ≤200 lines)
- Ralph Wiggum Loop enhanced (file-movement completion)

**Agent Context Updated**: CLAUDE.md now includes Phase 3 technologies (python-frontmatter, pandas, psutil)

## Outcome

- ✅ Impact: Complete architectural design ready for implementation — transforms reactive assistant into proactive autonomous business partner with revenue tracking, CEO briefings, Odoo sync, watchdog monitoring, and audit logging
- 🧪 Tests: Research validated 10 technical decisions; design includes unit test strategy for all 6 modules + 6 end-to-end integration test scenarios; quickstart provides 4 verification tests
- 📁 Files: plan.md (20,000+ words), research.md (10,000+ words), data-model.md (7 entities), contracts/ (file schemas + module interfaces), quickstart.md (30-min setup guide)
- 🔁 Next prompts: /sp.tasks (generate 42 implementation tasks across 8 phases), then begin coding with Phase 1 Setup
- 🧠 Reflection: Plan successfully balances complexity (6 major features) with implementation clarity (7 sequential phases, each independently testable). All new logic in /phase-3-gold folder preserves Phase 2 backward compatibility. Estimated 10-12 days implementation with parallel work opportunities (Business Intelligence + Odoo can run concurrently).

## Evaluation notes (flywheel)

- Failure modes observed: none — planning completed without blockers; all research questions resolved; constitution gates passed
- Graders run and results (PASS/FAIL): Constitution Check PASS (6/6 gates), Design Validation PASS (all entities/contracts defined), Quickstart Validation PASS (verification tests included)
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): proceed to /sp.tasks to break down plan.md into granular tasks; implement Phase 1 (Setup) first to validate project structure before tackling complex Business Intelligence logic
