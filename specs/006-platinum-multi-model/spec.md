# Feature Specification: Phase 4 — Platinum Tier (Cloud Executive + Multi-Model Brain)

**Feature Branch**: `006-platinum-multi-model`
**Created**: 2026-03-11
**Status**: Draft
**Input**: User description: "Create the technical specification for Phase 4: Platinum Tier (Cloud Executive + Multi-Model Brain). SCOPE: 1. Multi-Model Support 2. Cloud VM Deployment 3. Zero-Secret Vault Sync 4. Domain Specialisation 5. Delegation Protocol."

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Switchable LLM Provider (Priority: P1)

The operator configures `LLM_PROVIDER=groq` (or `anthropic` / `openrouter`) in `.env`. From that moment all AI reasoning calls inside `brain.py` route to that provider with no code changes required. Switching back is a one-line env change.

**Why this priority**: Unlocks cost-free cloud operation (Groq/Llama-3) and is the prerequisite for every other Platinum capability.

**Independent Test**: Set `LLM_PROVIDER=groq`, run any existing skill that calls `brain.py`, verify the response is produced by Groq without touching code.

**Acceptance Scenarios**:

1. **Given** `LLM_PROVIDER=anthropic` in `.env`, **When** brain.py is invoked, **Then** the Anthropic Claude API is used and a valid response is returned.
2. **Given** `LLM_PROVIDER=groq` in `.env`, **When** brain.py is invoked, **Then** the Groq API with Llama-3 is used and a valid response is returned.
3. **Given** `LLM_PROVIDER=openrouter` in `.env`, **When** brain.py is invoked, **Then** the OpenRouter API is used and a valid response is returned.
4. **Given** an unsupported value for `LLM_PROVIDER`, **When** brain.py initialises, **Then** a clear configuration error is raised listing valid providers.

---

### User Story 2 — Cloud VM Running Watchdog 24/7 (Priority: P2)

A headless Ubuntu cloud VM is provisioned and configured to run the Watchdog loop and all assigned Sentinels continuously, powered by Groq/Llama-3. The operator can SSH in, check logs, and confirm the system is live. No browser GUI is required.

**Why this priority**: Enables always-on monitoring without requiring the local machine to stay awake.

**Independent Test**: SSH into VM, confirm `watchdog_loop` process is running via PM2, drop a test file into the vault sync path, and verify a response file appears within 60 seconds.

**Acceptance Scenarios**:

1. **Given** a freshly provisioned Ubuntu VM with the setup script run, **When** the operator issues `pm2 status`, **Then** `watchdog_loop` and all Sentinels show status `online`.
2. **Given** the VM is running, **When** a low-stakes action file arrives in the vault sync folder, **Then** the Cloud Agent processes it using Groq and writes the result within 60 seconds.
3. **Given** a VM reboot, **When** the VM comes back online, **Then** PM2 auto-starts all services without operator intervention.

---

### User Story 3 — Zero-Secret Vault Sync (Priority: P2)

The `/AI_Employee_Vault` directory is mirrored between cloud and local via a Git-based sync mechanism. `.env` files, session tokens, and browser cookies are never committed or pushed. Only Markdown state files are synced.

**Why this priority**: Allows the cloud agent to read task files and the local agent to act on cloud-generated approvals, without secrets ever leaving their origin machine.

**Independent Test**: Create a test Markdown file on the local vault, run the sync, verify it appears on the cloud VM's vault copy. Verify `.env` and `sessions/` are absent from the sync history.

**Acceptance Scenarios**:

1. **Given** a new Markdown file is created in `AI_Employee_Vault/Needs_Action/` on local, **When** sync runs, **Then** the file appears in the cloud VM's vault copy within the sync interval.
2. **Given** a `.env` file exists in the working directory, **When** sync runs, **Then** `.env` is NOT present in the sync target (gitignore enforced).
3. **Given** a file in `sessions/` or `cookies/`, **When** sync runs, **Then** the file is NOT synced to the cloud.
4. **Given** the cloud agent writes a file to `AI_Employee_Vault/Pending_Approval/`, **When** sync runs back to local, **Then** the local agent detects and acts on the approval file.

---

### User Story 4 — Domain-Specialised Agents (Priority: P3)

The system operates two distinct agents: the Cloud Agent (Groq) handles high-frequency, low-sensitivity tasks; the Local Agent (Claude) handles sensitive, high-stakes finalisation tasks. Each agent only claims the files designated for its domain.

**Why this priority**: Separates risk — credentials and financial decisions stay local; cost-intensive monitoring runs free on the cloud.

**Independent Test**: Drop an email-triage action file tagged `domain: cloud`. Confirm only the Cloud Agent processes it. Drop a financial-approval file tagged `domain: local`. Confirm only the Local Agent processes it.

**Acceptance Scenarios**:

1. **Given** a file tagged `domain: cloud` in its YAML front-matter, **When** both agents are running, **Then** only the Cloud Agent claims and processes the file.
2. **Given** a file tagged `domain: local` in its YAML front-matter, **When** both agents are running, **Then** only the Local Agent claims and processes the file.
3. **Given** a Social Drafting file, **When** the Cloud Agent processes it, **Then** a draft is written to `AI_Employee_Vault/Plans/` awaiting human approval before the Local Agent posts it.
4. **Given** a Financial Finalisation file, **When** processed by the Local Agent, **Then** the Odoo draft invoice is confirmed and the approval file is moved to `Done/`.

---

### User Story 5 — Claim-by-Move Delegation Protocol (Priority: P3)

An agent claims a task file by atomically moving it from `Needs_Action/` to `In_Progress/<agent-id>/`. No two agents can process the same file. On completion the agent moves the file to `Done/` (or `Pending_Approval/` for human-review tasks).

**Why this priority**: Prevents double-processing in a distributed environment without requiring a shared database or network lock.

**Independent Test**: Simulate two agents attempting to claim the same file simultaneously. Verify exactly one succeeds and the other skips gracefully.

**Acceptance Scenarios**:

1. **Given** a file in `Needs_Action/`, **When** an agent claims it, **Then** the file is atomically moved to `In_Progress/<agent-id>/` before processing begins.
2. **Given** a file already in `In_Progress/cloud/`, **When** the local agent scans `Needs_Action/`, **Then** the local agent does NOT attempt to process it.
3. **Given** a completed task, **When** the agent finishes, **Then** the file is moved to `Done/` (or `Pending_Approval/` for HITL tasks) with a completion timestamp in its YAML front-matter.
4. **Given** an agent crashes mid-task, **When** the watchdog restarts, **Then** stale `In_Progress/` files older than `CLAIM_TTL_MINUTES` are reclaimed and moved back to `Needs_Action/`.

---

### Edge Cases

- What happens when the Groq API is unavailable mid-task? Agent writes an error file to `Needs_Action/` rather than silently dropping the task.
- What happens when Git sync conflicts occur (both agents modify the same vault file)? Last-write-wins with a conflict log entry in `AI_Employee_Vault/Logs/`.
- What happens when `LLM_PROVIDER` is missing from `.env`? System defaults to `anthropic` and logs a warning.
- What happens when the PM2-managed process crashes repeatedly beyond the restart limit? PM2 writes an alert file to the vault.
- What happens when a file in `In_Progress/` is older than TTL but the agent is still running slowly? A heartbeat file prevents premature reclaim.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `brain.py` MUST route all LLM calls to the provider specified by `LLM_PROVIDER` in `.env` (valid values: `anthropic`, `groq`, `openrouter`).
- **FR-002**: `brain.py` MUST raise a descriptive `ConfigurationError` on startup if `LLM_PROVIDER` is set to an unsupported value.
- **FR-003**: `brain.py` MUST support model name overrides per provider via `.env` (e.g., `GROQ_MODEL`, `ANTHROPIC_MODEL`, `OPENROUTER_MODEL`).
- **FR-004**: The Cloud VM setup MUST be fully automated via a single idempotent shell script (`setup_vm.sh`) that installs dependencies, clones the repo, and starts PM2-managed services.
- **FR-005**: PM2 MUST be configured to auto-start all services on VM reboot (`pm2 startup` + `pm2 save`).
- **FR-006**: The vault sync mechanism MUST enforce that `.env`, `sessions/`, `cookies/`, and any file matching `*.secret` are NEVER committed or synced.
- **FR-007**: Vault sync MUST run on a configurable interval (default: 60 seconds).
- **FR-008**: Each action file MUST carry a `domain` field in its YAML front-matter (`cloud` or `local`) to designate the responsible agent.
- **FR-009**: Agents MUST only claim files whose `domain` matches their own identity (`AGENT_ID` in `.env`).
- **FR-010**: File claiming MUST be atomic: the agent moves the file from `Needs_Action/` to `In_Progress/<AGENT_ID>/` as a single filesystem rename operation before processing begins.
- **FR-011**: Stale `In_Progress/` files (age > `CLAIM_TTL_MINUTES`, default: 30) MUST be reclaimed and moved back to `Needs_Action/` by the watchdog, unless a valid heartbeat file exists for the owning agent.
- **FR-012**: The Cloud Agent MUST handle: Email Triage, Social Drafting, and System Health monitoring task types.
- **FR-013**: The Local Agent MUST handle: Financial Finalisation, WhatsApp dispatch, and final Social Post execution task types.
- **FR-014**: Cloud-to-Local handoff MUST occur by the Cloud Agent writing a trigger file to `AI_Employee_Vault/Pending_Approval/` with `domain: local`.
- **FR-015**: All Platinum code MUST reside in `/phase-4-platinum/` and each file MUST stay within the 200-line constraint.

### Key Entities

- **ActionFile**: A Markdown file with YAML front-matter; carries `domain`, `task_type`, `status`, `claimed_by`, `claimed_at`, `completed_at`.
- **Agent**: A running process identified by `AGENT_ID`; has a designated `domain`, an LLM provider, and a set of handled `task_type` values.
- **Brain**: The LLM abstraction layer; accepts a prompt + context and returns a string; provider-agnostic interface.
- **VaultSync**: The Git-based sync service; pushes/pulls vault Markdown; enforces secret exclusions via `.gitignore`.
- **HeartbeatFile**: Written by an active agent to `In_Progress/<AGENT_ID>/.heartbeat`; updated periodically to prove liveness.
- **PM2Config**: Ecosystem config file defining all managed processes (watchdog, sentinels, vault-sync cron).

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Switching the LLM provider requires only a single `.env` change — no code modifications — and takes effect within 30 seconds after restart.
- **SC-002**: The Cloud VM processes 100% of `domain: cloud` tasks without human intervention during a 24-hour unattended run.
- **SC-003**: Zero secrets (`.env` contents, session tokens) appear in the vault Git history after 30 days of operation.
- **SC-004**: Vault state is consistent across cloud and local within 120 seconds of any file change under normal network conditions.
- **SC-005**: No task file is processed more than once across both agents, verified over 50 concurrent test files.
- **SC-006**: A stale `In_Progress/` file (simulated crash) is reclaimed and retried within `CLAIM_TTL_MINUTES + 60` seconds.
- **SC-007**: Cloud VM setup completes end-to-end (provision → PM2 online) in under 15 minutes via the setup script.
- **SC-008**: The Local Agent completes financial finalisation tasks within 60 seconds of receiving a `domain: local` trigger file.

---

## Assumptions

- Cloud VM is Ubuntu 22.04 LTS on any major provider (AWS, GCP, DigitalOcean, Hetzner).
- Git is the vault sync transport; the shared repo is private (GitHub/GitLab).
- PM2 (Node.js process manager) is available on both cloud and local machines.
- Groq API free tier is sufficient for high-frequency monitoring tasks.
- OpenRouter support is included for future flexibility but is not required for MVP.
- The vault Git repo contains only Markdown files; binary assets are excluded via `.gitignore`.
- `uv` is the Python dependency manager on all machines.
- The 200-line-per-file constraint from the project constitution is strictly enforced.

---

## Out of Scope

- Real-time bidirectional sync (CRDT-based); Git pull/push is sufficient.
- Multi-tenant support (multiple operators); single-operator deployment assumed.
- Encrypted vault at rest; OS-level disk encryption is the operator's responsibility.
- Web dashboard for agent status; `pm2 status` is sufficient.
- Auto-provisioning via Terraform/Pulumi; the setup script is manual but idempotent.
