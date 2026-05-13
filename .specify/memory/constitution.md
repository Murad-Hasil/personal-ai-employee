<!--
SYNC IMPACT REPORT
==================
Version change: [TEMPLATE — no prior version] → 1.0.0
Bump rationale: Initial constitution ratification (MAJOR — first concrete version from blank template).

Modified principles: none (all newly defined from template placeholders)
Added sections:
  - Core Principles (6 principles)
  - Vault Structure & Folder Conventions
  - Development Workflow & Phase Governance
  - Governance

Removed sections: none (template comments stripped after replacement)

Templates checked:
  ✅ .specify/templates/plan-template.md — Constitution Check section present; no changes needed.
  ✅ .specify/templates/spec-template.md — Scope/requirements sections align; no changes needed.
  ✅ .specify/templates/tasks-template.md — Phase structure aligns with vault-phase model; no changes needed.
  ⚠ .specify/templates/commands/ — No command files found at expected path; no updates possible.

Deferred TODOs:
  - RATIFICATION_DATE set to 2026-02-19 (today, first authoring date).
  - No team/user identifier available; USER left as "project-owner".
-->

# Personal AI Employee Constitution

## Core Principles

### I. Four-Layer Architecture (NON-NEGOTIABLE)

The system MUST be built on exactly four layers with clearly separated responsibilities:

- **Brain (Claude)**: All reasoning, decision-making, and language understanding.
  No business logic may live outside a Claude prompt or Agent Skill.
- **Memory (Obsidian Vault)**: The authoritative source of truth for all state,
  tasks, logs, and artifacts. The vault is local-first; no cloud storage replaces it.
- **Senses (Python Watchers)**: Event-driven file-system monitors and API pollers
  that surface signals to the Brain. Watchers MUST NOT make decisions; they only
  relay observations.
- **Hands (MCP Tools)**: Discrete, auditable actions executed on behalf of the Brain.
  Every external side-effect (email send, API call, file write outside the vault)
  MUST be routed through a registered MCP tool.

**Rationale**: Strict layer separation ensures each component can be tested,
replaced, or audited independently and prevents decision logic from leaking
into infrastructure code.

### II. Local-First Data Sovereignty

All primary data, task state, logs, briefings, and the management dashboard
MUST reside in the local Obsidian vault (`/AI_Employee_Vault`). Cloud or
remote storage is permissible as a secondary sync target only — it MUST NOT
be the authoritative source of truth during the active phases.

**Rationale**: Local-first guarantees operation without network dependency,
protects sensitive business data, and keeps the human owner in full control
of all information.

### III. Secrets Hygiene (NON-NEGOTIABLE)

Secrets, API keys, tokens, and credentials MUST NEVER appear in:
- Any Markdown file
- Any file within the Obsidian vault
- Any file committed to version control

All secrets MUST be stored in `.env` files at the project root. `.env` files
MUST be listed in `.gitignore` before the first commit. References to secrets
in code MUST use environment variable lookups only.

**Rationale**: The vault is designed to be readable and potentially shareable.
Leaking credentials through it would be an unrecoverable security incident.

### IV. Human-in-the-Loop (HITL) Safety Gate (NON-NEGOTIABLE)

Any action classified as sensitive MUST pass through a file-based approval
workflow before execution. Sensitive actions include but are not limited to:
payments, external sends (email, LinkedIn, API POST with financial or personal
data), and bulk data deletions.

Workflow:
1. Brain writes a proposed action to `/AI_Employee_Vault/Needs_Action/`.
2. Human reviews and moves the file to `/AI_Employee_Vault/Approved/` or
   `/AI_Employee_Vault/Rejected/`.
3. A Python Watcher detects the folder transition and signals the Brain.
4. The Brain executes (via MCP) only if the file is in `/Approved/`.

No code path MUST bypass this gate for sensitive actions under any condition,
including error-recovery routines.

**Rationale**: Autonomous AI agents acting on financial or communication
channels without human review represent an unacceptable risk to the business.

### V. Modular Agent Skills

All AI-executed functionality MUST be implemented as discrete, independently
testable "Agent Skills". Each skill:
- Has a single, named responsibility.
- Accepts a structured input and produces a structured output.
- Is stored as a standalone module (file or class) with no hidden shared state.
- Can be invoked and tested in isolation without running the full agent loop.

Skills MUST NOT grow into multi-responsibility blobs. When a skill exceeds one
clear purpose, it MUST be split before the next phase begins.

**Rationale**: Modular skills make the system auditable, replaceable, and safe
to extend without introducing regressions in unrelated capabilities.

### VI. Ralph Wiggum Autonomous Loop

Autonomous task completion MUST follow the "Ralph Wiggum" loop pattern:

1. **Watch**: A Sense detects an event or trigger in the vault or external system.
2. **Read**: The Brain reads the relevant vault file(s) to understand context.
3. **Decide**: The Brain applies reasoning and selects an Agent Skill to invoke.
4. **Act**: The Hands (MCP) execute the skill's output action.
5. **Write**: The Brain records the outcome back to the vault (log, status update).
6. **Loop**: Return to Watch.

HITL gates interrupt the loop between Decide and Act for sensitive actions.
Error states MUST be written to `/AI_Employee_Vault/Logs/` and surfaced in
the Dashboard before any retry is attempted.

**Rationale**: A named, documented loop pattern makes the autonomous behavior
predictable, auditable, and debuggable by the human owner at any step.

## Vault Structure & Folder Conventions

The Obsidian vault MUST maintain the following canonical folder structure.
No phase implementation may create folders outside this structure without
a constitution amendment.

```
/AI_Employee_Vault/        ← vault root (local Obsidian)
  /Inbox/                  ← unprocessed inputs awaiting Brain triage
  /Needs_Action/           ← HITL queue: pending human approval
  /Plans/                  ← multi-step plans authored by the Brain
  /Approved/               ← HITL-cleared actions awaiting execution
  /Rejected/               ← HITL-rejected actions (kept for audit)
  /Done/                   ← completed tasks and closed items
  /Logs/                   ← append-only execution and error logs
  /Accounting/             ← financial records and transaction summaries
  /Briefings/              ← generated CEO/owner briefing documents
  /Company_Handbook.md     ← standing operating procedures for the Brain
  /Dashboard.md            ← live status view; updated by the Brain each loop
  /Business_Goals.md       ← strategic objectives read by the Brain for context
```

Files within the vault MUST use Markdown format. Structured data (lists,
tables, front-matter YAML) is preferred over prose for machine-readable fields.

## Development Workflow & Phase Governance

### Phase Sequence

Development MUST proceed through phases in strict order. No phase may be
started until the prior phase is complete and its deliverables are committed.

| Phase | Name | Key Deliverables |
|-------|------|-----------------|
| phase-1-bronze | Foundation | Vault scaffold, `Dashboard.md`, one File System Watcher, basic Claude read/write loop |
| phase-2-silver | Functional Assistant | Multiple Watchers, Email/LinkedIn skills, MCP integration, full HITL workflow |
| phase-3-gold | Autonomous Employee | Odoo integration, Weekly CEO Briefing skill, error recovery, full Ralph Wiggum loop |
| phase-4-platinum | Production Employee | Cloud deployment (24/7 uptime), domain specialization, vault synchronization |

### Workflow Sequence (per phase)

Every feature within a phase MUST follow this sequence without exception:

```
Specify → Plan → Tasks → Implement
```

- **Specify**: Capture user requirements in `specs/<feature>/spec.md`.
- **Plan**: Produce architecture decisions in `specs/<feature>/plan.md`.
- **Tasks**: Generate testable tasks in `specs/<feature>/tasks.md`.
- **Implement**: Write code only inside the designated phase folder.

**No code MUST be created outside the designated phase folder prior to
the Implement step.**

### Phase Folder Convention

Source code for each phase lives under its phase folder:

```
/phase-1-bronze/
/phase-2-silver/
/phase-3-gold/
/phase-4-platinum/
```

Cross-phase shared utilities are permissible only after explicit planning
and documentation as a shared module with its own spec.

## Governance

This constitution supersedes all other project guidelines, verbal agreements,
and ad-hoc decisions. Any practice that conflicts with a principle stated here
is invalid until the constitution is amended.

**Amendment Procedure**:
1. Propose the change with a rationale (what breaks, what improves).
2. Identify all dependent templates and docs that require updates.
3. Run the consistency propagation checklist (Section 4 of `sp.constitution`).
4. Increment the version number per semantic versioning rules (see below).
5. Record the amendment in this file's Sync Impact Report comment block.
6. Commit with message: `docs: amend constitution to vX.Y.Z (<summary>)`.

**Versioning Policy**:
- **MAJOR**: Removal or backward-incompatible redefinition of a principle.
- **MINOR**: New principle or section added, or materially expanded guidance.
- **PATCH**: Clarifications, wording fixes, or non-semantic refinements.

**Compliance Review**: Every plan (`/sp.plan`) MUST include a Constitution
Check gate that validates the proposed design against all six principles before
implementation begins.

**Version**: 1.0.0 | **Ratified**: 2026-02-19 | **Last Amended**: 2026-02-19
