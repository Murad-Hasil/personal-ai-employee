---
id: "0001"
title: Phase 3 Gold Tier Spec Creation
stage: spec
date: 2026-02-20
surface: agent
model: claude-sonnet-4-5-20250929
feature: 003-phase-3-gold
branch: 003-phase-3-gold
user: brownie
command: /sp.specify
labels: ["spec","phase-3","gold-tier","business-intelligence","ceo-briefing","odoo","watchdog","audit-logging"]
links:
  spec: specs/003-phase-3-gold/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-phase-3-gold/spec.md
  - specs/003-phase-3-gold/checklists/requirements.md
tests:
  - Spec quality validation: 16/16 checks passed
  - Zero [NEEDS CLARIFICATION] markers
  - All user stories have independent tests
---

## Prompt

Create the technical specification for Phase 3: Gold Tier (Autonomous Employee).

SCOPE:
1. Business Intelligence: Implement the "Business Handover" logic. Claude must read 'Business_Goals.md' and 'Bank_Transactions.md' to track revenue vs. targets.
2. Proactive Reporting: Implement the "Monday Morning CEO Briefing" generator (Page 14). It must summarize revenue, identify bottlenecks (tasks in /Done that took too long), and provide cost-optimization suggestions.
3. Accounting Integration: Define the integration with Odoo Community via the 'odoo-mcp' (JSON-RPC) for local accounting automation.
4. Advanced Autonomy: Formalize the "Ralph Wiggum" loop (Page 12). Implement the "File Movement" completion strategy where the loop exits only when a task file successfully moves to /Done.
5. System Reliability: Implement the "Watchdog Process" (Page 18) in Python to monitor and auto-restart failed Sentinel scripts (Gmail/Filesystem Watchers).
6. Audit & Transparency: Implement structured JSON Audit Logging (Page 16) for every external action taken by the AI.

CONSTRAINTS:
- All new logic, templates, and scripts must be stored in the '/phase-3-gold' folder.
- Follow the exact Markdown schemas for 'Business_Goals.md' and 'CEO_Briefing.md' provided in the blueprint.
- Ensure the Watchdog process uses the PID-check pattern defined in the documentation.

## Response snapshot

Created comprehensive Phase 3 specification with 6 prioritized user stories:
- **US1 (P1)**: Business Goals Tracking — revenue vs. targets from Business_Goals.md and Bank_Transactions.md
- **US2 (P2)**: Monday Morning CEO Briefing — weekly executive summary with revenue, velocity, bottlenecks, cost optimization
- **US3 (P3)**: Odoo Accounting Integration — sync transactions to Odoo via JSON-RPC (optional)
- **US4 (P1)**: Enhanced Ralph Wiggum Loop — file-movement completion strategy ensures task atomicity
- **US5 (P2)**: Watchdog Process — monitors and auto-restarts crashed Gmail/Approval watchers
- **US6 (P3)**: Structured Audit Logging — JSON Lines format for all external actions

**Requirements**: 23 functional requirements, 5 key entities, 10 measurable success criteria
**Quality validation**: 16/16 checklist items passed, zero clarifications needed
**Branch**: 003-phase-3-gold created and checked out

## Outcome

- ✅ Impact: Complete Phase 3 specification ready for planning — transforms reactive assistant into proactive autonomous business partner
- 🧪 Tests: All 6 user stories have independent test criteria; 22 acceptance scenarios defined; 7 edge cases documented
- 📁 Files: specs/003-phase-3-gold/spec.md (10,800+ words), checklists/requirements.md (validation passed)
- 🔁 Next prompts: /sp.plan (architecture design), /sp.tasks (implementation breakdown)
- 🧠 Reflection: Spec successfully balances ambitious scope (6 major features) with clear MVP path (US1+US4 as P1 foundation). Odoo integration optional for flexibility.

## Evaluation notes (flywheel)

- Failure modes observed: none — spec generation completed without clarifications or rework
- Graders run and results (PASS/FAIL): Requirements checklist PASS (16/16), zero [NEEDS CLARIFICATION] markers, all mandatory sections complete
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): proceed to /sp.plan with US1+US4 as parallel P1 tracks
