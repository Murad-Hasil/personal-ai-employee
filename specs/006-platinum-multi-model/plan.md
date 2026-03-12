# Implementation Plan: Phase 4 — Platinum Tier (Cloud Executive + Multi-Model Brain)

**Branch**: `006-platinum-multi-model` | **Date**: 2026-03-11 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/006-platinum-multi-model/spec.md`

---

## Summary

Phase 4 Platinum upgrades the Personal AI Employee from a local-only Gold-tier system to a distributed, always-on production system. It introduces a provider-agnostic `Brain` abstraction (Anthropic/Groq/OpenRouter via `.env` toggle), a Git-based vault sync service, a domain-specialised dual-agent topology (Cloud=Groq, Local=Claude), and an atomic Claim-by-Move coordination protocol. All code lives in `/phase-4-platinum/` and every file stays within the 200-line constitution limit.

---

## Technical Context

**Language/Version**: Python 3.12 (pinned via `uv python pin 3.12`)
**Primary Dependencies**: `anthropic>=0.83.0`, `groq>=0.9.0`, `openai>=1.30.0` (OpenRouter adapter), `watchdog>=6.0.0`, `python-dotenv>=1.2.1`, `python-frontmatter>=1.0.0`, `psutil>=5.9.0`
**Storage**: Local Obsidian vault (`AI_Employee_Vault/`) — Markdown + YAML front-matter; Git remote for sync
**Testing**: `pytest` + vault fixture (temp dir with vault scaffold)
**Target Platform**: Ubuntu 22.04 LTS (cloud VM) + WSL2/macOS (local)
**Project Type**: Single Python project in `/phase-4-platinum/`
**Performance Goals**: Cloud agent processes `domain: cloud` tasks within 60s of vault sync; vault sync completes within 120s under normal network
**Constraints**: 200-line per-file; no secrets in vault or Git history; atomic claim via `os.rename()`
**Scale/Scope**: Single operator, 2 agents (cloud + local), ~50 concurrent ActionFiles

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Four-Layer Architecture | ✅ PASS | Brain (LLM abstraction), Memory (vault), Senses (watchers + sentinels), Hands (MCP) — all layers preserved; Brain now swappable |
| II. Local-First Data Sovereignty | ✅ PASS | Vault remains authoritative on local; cloud is a secondary sync target only; `In_Progress/` excluded from sync |
| III. Secrets Hygiene | ✅ PASS | `.env` + `*.secret` + `sessions/` in `.gitignore` before first push; cloud VM holds only Groq key |
| IV. HITL Safety Gate | ✅ PASS | `release(outcome="pending_approval")` writes to `Pending_Approval/` for all sensitive handoffs; no bypass path |
| V. Modular Agent Skills | ✅ PASS | `brain.py` + `providers/` are new discrete modules; `claim_manager.py` is a standalone skill; 200-line limit enforced |
| VI. Ralph Wiggum Loop | ✅ PASS | Cloud: Watch→Read→Decide(Groq)→Act→Write→Loop; Local: Watch(Pending_Approval)→HITL→Act(MCP)→Write→Loop |

**No violations.** Complexity Tracking table not required.

---

## Project Structure

### Documentation (this feature)

```text
specs/006-platinum-multi-model/
├── plan.md              # This file
├── research.md          # Phase 0 — technology decisions
├── data-model.md        # Phase 1 — entities and state machines
├── quickstart.md        # Phase 1 — operator setup guide
├── contracts/
│   ├── brain_interface.md    # Brain.ask() contract
│   ├── claim_protocol.md     # ClaimManager contract + state machine
│   └── vault_sync.md         # Vault sync contract
└── tasks.md             # Phase 2 output (/sp.tasks — NOT created here)
```

### Source Code

```text
phase-4-platinum/
├── pyproject.toml               # uv project — Python 3.12, new deps
├── .env.example                 # Full env template (all providers documented)
├── .env.cloud.example           # Cloud-specific env template (Groq only)
├── setup_vm.sh                  # Idempotent Ubuntu 22.04 VM bootstrap script
├── ecosystem.config.js          # PM2 config — all processes (watchdog + sync + sentinels)
├── ecosystem.local.config.js    # PM2 config — local agent (watchdog + sentinels only)
├── ecosystem.cloud.config.js    # PM2 config — cloud agent (watchdog + sync + sentinels)
│
├── orchestrator/
│   ├── __init__.py
│   ├── brain.py                 # Brain class + provider factory (<200 lines)
│   ├── claim_manager.py         # ClaimManager + heartbeat thread (<200 lines)
│   ├── watchdog_loop.py         # Main loop (adapted from phase-3-gold) (<200 lines)
│   ├── startup_validator.py     # 3-stage startup check (<200 lines)
│   └── providers/
│       ├── __init__.py
│       ├── base_provider.py     # Abstract BaseProvider (<50 lines)
│       ├── anthropic_provider.py # AnthropicProvider (<100 lines)
│       ├── groq_provider.py      # GroqProvider (<100 lines)
│       └── openrouter_provider.py # OpenRouterProvider (<100 lines)
│
├── sentinels/
│   ├── __init__.py
│   ├── email_sentinel.py        # Watches Gmail (cloud domain) (<200 lines)
│   └── health_sentinel.py       # System health checks (cloud domain) (<200 lines)
│
├── skills/
│   ├── __init__.py
│   ├── triage_email.py          # Cloud skill: email triage + draft (<200 lines)
│   ├── draft_social_post.py     # Cloud skill: social content draft (<200 lines)
│   ├── finalize_invoice.py      # Local skill: Odoo invoice confirm (<200 lines)
│   └── execute_social_post.py   # Local skill: final social post send (<200 lines)
│
├── sync/
│   ├── vault_sync.sh            # Git add/commit/pull/push script
│   └── .gitignore.vault         # Template gitignore for vault repo
│
├── utils/
│   ├── __init__.py
│   ├── frontmatter_utils.py     # Read/write ActionFile YAML front-matter (<150 lines)
│   └── log_sanitizer.py         # Credential scrubbing filter (copy from gold) (<100 lines)
│
└── tests/
    ├── __init__.py
    ├── conftest.py              # Vault fixture, mock Brain, temp env
    ├── test_brain.py            # Provider dispatch + config error tests
    ├── test_claim_manager.py    # Atomic claim, stale reclaim, heartbeat tests
    ├── test_vault_sync.py       # Gitignore enforcement tests
    └── test_handoff.py          # End-to-end handoff scenario test
```

---

## Implementation Phases

### Step 1 — Project Scaffold

1. Create `/phase-4-platinum/` directory.
2. Run `uv init` and `uv python pin 3.12` inside it.
3. Add dependencies to `pyproject.toml`: `anthropic`, `groq`, `openai`, `watchdog`, `python-dotenv`, `python-frontmatter`, `psutil`.
4. Create `.env.example` and `.env.cloud.example` with all required variables documented.
5. Create `AI_Employee_Vault/.gitignore` template (`.gitignore.vault`) with secret exclusions.

**Acceptance**: `uv sync` completes; `python -c "import anthropic, groq, openai, watchdog"` succeeds.

---

### Step 2 — Multi-Model Brain

1. Create `orchestrator/providers/base_provider.py` — abstract `BaseProvider` with `complete()` method.
2. Create `orchestrator/providers/anthropic_provider.py` — wraps Anthropic Messages API.
3. Create `orchestrator/providers/groq_provider.py` — wraps Groq chat completions API.
4. Create `orchestrator/providers/openrouter_provider.py` — wraps OpenAI SDK with `base_url=https://openrouter.ai/api/v1`.
5. Create `orchestrator/brain.py` — `Brain` class with `__init__(provider=None)` that reads `LLM_PROVIDER` env var and instantiates the right provider; raises `ConfigurationError` on invalid value; exposes `ask(prompt, system, max_tokens)`.
6. Write `tests/test_brain.py` — unit tests for all three providers (mocked) + `ConfigurationError` on bad provider.

**Acceptance**: All `test_brain.py` tests pass with `LLM_PROVIDER` set to each valid value.

---

### Step 3 — Claim-by-Move Protocol

1. Create `orchestrator/claim_manager.py` — `ClaimManager` class with:
   - `try_claim(action_file)` → `os.rename()` to `In_Progress/<AGENT_ID>/`; updates YAML; starts heartbeat thread.
   - `release(action_file, outcome)` → moves to `Done/`, `Pending_Approval/`, or `Logs/`; stops heartbeat.
   - `reclaim_stale(vault_path)` → scans `In_Progress/`; reclaims files whose heartbeat is older than TTL.
2. Write `tests/test_claim_manager.py` — tests: successful claim, second-claim returns False, reclaim on stale, heartbeat file written.

**Acceptance**: All `test_claim_manager.py` tests pass; concurrent claim test confirms only one agent succeeds.

---

### Step 4 — Vault Sync Service

1. Create `sync/vault_sync.sh` — bash script: `git add -A`, `git commit --allow-empty -m "sync: <timestamp>"`, `git pull --rebase`, `git push`; writes errors to `Logs/sync-error.md`.
2. Create `sync/.gitignore.vault` — template with all secret exclusion rules.
3. Create `ecosystem.cloud.config.js` and `ecosystem.local.config.js` with cron vault-sync job.
4. Write `tests/test_vault_sync.py` — verify `.env` and `sessions/` not staged after `git add -A` with the vault gitignore in place.

**Acceptance**: `vault_sync.sh` runs without error on a temp Git repo; secret files verified absent from staging.

---

### Step 5 — Domain-Specialised Skills

**Cloud skills** (AGENT_DOMAIN=cloud):
1. `skills/triage_email.py` — reads email action file, calls `Brain.ask()` for triage decision + draft reply, writes `Pending_Approval/` file with `domain: local`.
2. `skills/draft_social_post.py` — reads social request, calls `Brain.ask()` for post draft, writes `Plans/` file.

**Local skills** (AGENT_DOMAIN=local):
3. `skills/finalize_invoice.py` — reads approved invoice file, calls Odoo XML-RPC to confirm draft invoice, moves to `Done/`.
4. `skills/execute_social_post.py` — reads approved social post from `Approved/`, calls MCP social tool, moves to `Done/`.

**Acceptance**: Each skill can be invoked in isolation with a fixture ActionFile and produces the correct output file in the correct vault folder.

---

### Step 6 — Platinum Watchdog Loop

1. Create `orchestrator/watchdog_loop.py` — adapted from phase-3-gold; adds:
   - Domain filter: only processes files where `domain == AGENT_DOMAIN`.
   - `ClaimManager.reclaim_stale()` on each loop iteration.
   - Heartbeat integration.
   - Skill dispatch map keyed by `task_type`.
2. Create `orchestrator/startup_validator.py` — validates `Brain` instantiation, `VAULT_PATH` exists, `In_Progress/<AGENT_ID>/` folder created.

**Acceptance**: Watchdog starts and runs for 60s without errors; drops a test ActionFile and verifies it is processed correctly.

---

### Step 7 — Cloud VM Setup Script

1. Create `setup_vm.sh` — idempotent bash script:
   - Installs `git`, `curl`, `python3`, `nodejs`, `npm`.
   - Installs `pm2` globally.
   - Installs `uv`.
   - Clones project repo.
   - Runs `uv sync` in `phase-4-platinum/`.
   - Creates PM2 ecosystem from `ecosystem.cloud.config.js`.
   - Runs `pm2 startup` + `pm2 save`.
2. Idempotency: each install step checks `command -v <tool>` before installing.

**Acceptance**: Running `setup_vm.sh` twice on a clean Ubuntu 22.04 VM produces identical `pm2 status` output both times.

---

### Step 8 — Platinum Verification (Hand-off Test)

1. Write `tests/test_handoff.py` — integration test that:
   a. Creates a test ActionFile with `task_type: email_triage, domain: cloud`.
   b. Runs cloud watchdog step (without PM2).
   c. Verifies file appears in `Pending_Approval/` with `domain: local`.
   d. Simulates human approval (moves to `Approved/`).
   e. Runs local watchdog step.
   f. Verifies file appears in `Done/`.

**Acceptance**: `pytest tests/test_handoff.py` passes; test completes in under 10s with mocked Brain + MCP.

---

## Dependency Graph

```
Step 1 (Scaffold)
    └── Step 2 (Brain)
            └── Step 3 (Claim Manager)
                    └── Step 5 (Skills)
                            └── Step 6 (Watchdog)
                                    ├── Step 7 (VM Setup)
                                    └── Step 8 (Handoff Test)
        Step 4 (Vault Sync) ──────── Step 7 (VM Setup)
```

---

## Risk Register

| Risk | Likelihood | Blast Radius | Mitigation |
|------|-----------|-------------|------------|
| Groq API rate limit during testing | Medium | Cloud agent stalls | Mocked provider in tests; `GROQ_MODEL=llama3-8b-8192` (free tier) |
| Git rebase conflict on vault sync | Low | Sync blocked until resolved | Write conflict notice to `Logs/`; sync continues with `--continue` |
| `os.rename()` fails across filesystems | Low | Claim atomicity broken | Startup validator checks vault and `In_Progress/` are on same filesystem |
| PM2 process max-restart limit hit | Low | Agent offline | PM2 writes to vault `Logs/`; operator alerted via Dashboard.md |

---

## ADR Candidates

Two decisions in this plan meet the significance threshold:

1. **LLM Abstraction Strategy** — provider-dispatch pattern chosen over LiteLLM/LangChain.
2. **Vault Sync Transport** — Git chosen over Syncthing/rsync.

📋 Architectural decision detected: Provider-dispatch pattern for multi-model Brain abstraction — Document? Run `/sp.adr multi-model-brain-provider-dispatch`

📋 Architectural decision detected: Git-based vault sync strategy (transport + secret exclusion) — Document? Run `/sp.adr git-vault-sync-strategy`
