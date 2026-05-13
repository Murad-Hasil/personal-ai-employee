# Tasks: Phase 4 — Platinum Tier (Cloud Executive + Multi-Model Brain)

**Input**: Design documents from `/specs/006-platinum-multi-model/`
**Prerequisites**: plan.md ✅ spec.md ✅ research.md ✅ data-model.md ✅ contracts/ ✅ quickstart.md ✅
**Branch**: `006-platinum-multi-model`
**Date**: 2026-03-11

**Tests**: Not explicitly requested in spec. Verification tests are included only for the final Platinum Test Cycle (US7/handoff scenario).

**Organization**: Tasks grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no shared dependencies)
- **[Story]**: User story this task belongs to (US1–US7)
- 200-line limit enforced per file (constitution requirement)
- All code strictly in `/phase-4-platinum/` except root-level config updates

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the `/phase-4-platinum/` project skeleton. Blocks all subsequent work.

- [x] T001 Create directory structure: `phase-4-platinum/{orchestrator/providers,sentinels,skills,sync,utils,tests}`
- [x] T002 Run `uv init` and `uv python pin 3.12` inside `phase-4-platinum/`
- [x] T003 Add dependencies to `phase-4-platinum/pyproject.toml`: `anthropic>=0.83.0`, `groq>=0.9.0`, `openai>=1.30.0`, `watchdog>=6.0.0`, `python-dotenv>=1.2.1`, `python-frontmatter>=1.0.0`, `psutil>=5.9.0`
- [x] T004 Run `uv sync` inside `phase-4-platinum/` and verify all imports succeed
- [x] T005 [P] Create `phase-4-platinum/.env.example` documenting all required variables: `LLM_PROVIDER`, `AGENT_ID`, `AGENT_DOMAIN`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `GROQ_API_KEY`, `GROQ_MODEL`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `VAULT_PATH`, `VAULT_SYNC_REMOTE`, `VAULT_SYNC_BRANCH`, `CLAIM_TTL_MINUTES`, `HEARTBEAT_INTERVAL`, `WATCHDOG_CHECK_INTERVAL`
- [x] T006 [P] Create `phase-4-platinum/.env.cloud.example` with cloud-only vars: `LLM_PROVIDER=groq`, `AGENT_ID=cloud`, `AGENT_DOMAIN=cloud`, `GROQ_API_KEY`, `GROQ_MODEL`, `VAULT_PATH`, `VAULT_SYNC_REMOTE`
- [x] T007 [P] Create `phase-4-platinum/tests/conftest.py` with: (a) `vault_dir` fixture creating temp vault scaffold with `Needs_Action/`, `In_Progress/cloud/`, `In_Progress/local/`, `Pending_Approval/`, `Approved/`, `Done/`, `Logs/`; (b) `mock_brain` fixture returning a Brain stub that echoes `"mock response"`
- [x] T008 [P] Create `phase-4-platinum/utils/log_sanitizer.py` (copy and adapt from `phase-3-gold/utils/log_sanitizer.py`): credential-scrubbing logging filter, `get_sanitizing_filter()` function, under 100 lines

**Checkpoint**: `uv sync` clean; directory tree matches plan.md structure; conftest.py importable.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core abstractions that ALL user stories depend on. Must complete before any story work begins.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [x] T009 Create `phase-4-platinum/orchestrator/providers/base_provider.py`: abstract `BaseProvider` class with abstract method `complete(prompt: str, system: str, max_tokens: int) -> str`; under 50 lines
- [x] T010 Create `phase-4-platinum/utils/frontmatter_utils.py`: functions `read_frontmatter(path: Path) -> dict` and `write_frontmatter(path: Path, updates: dict) -> None` using `python-frontmatter`; handles missing keys gracefully; under 150 lines
- [x] T011 Create `phase-4-platinum/orchestrator/providers/__init__.py` exporting `BaseProvider`
- [x] T012 Create `phase-4-platinum/orchestrator/__init__.py` (empty)
- [x] T013 [P] Create `phase-4-platinum/skills/__init__.py` (empty)
- [x] T014 [P] Create `phase-4-platinum/sentinels/__init__.py` (empty)
- [x] T015 [P] Create `phase-4-platinum/utils/__init__.py` (empty)

**Checkpoint**: `from phase_4_platinum.orchestrator.providers.base_provider import BaseProvider` succeeds; `frontmatter_utils` reads/writes YAML front-matter in a temp `.md` file.

---

## Phase 3: User Story 1 — Switchable LLM Provider (Priority: P1) 🎯 MVP

**Goal**: `brain.py` dispatches to Anthropic, Groq, or OpenRouter based on `LLM_PROVIDER` env var with no code changes to switch providers.

**Independent Test**: Set `LLM_PROVIDER=groq` + valid `GROQ_API_KEY` → `Brain().ask("hello")` returns a non-empty string from Groq. Set `LLM_PROVIDER=invalid` → `ConfigurationError` raised on `Brain()` init.

### Implementation for User Story 1

- [x] T016 [P] [US1] Create `phase-4-platinum/orchestrator/providers/anthropic_provider.py`: `AnthropicProvider(BaseProvider)` that calls `anthropic.Anthropic().messages.create()` with `model=ANTHROPIC_MODEL` env var (default `claude-sonnet-4-6`); implements `complete()`; under 100 lines
- [x] T017 [P] [US1] Create `phase-4-platinum/orchestrator/providers/groq_provider.py`: `GroqProvider(BaseProvider)` that calls `groq.Groq().chat.completions.create()` with `model=GROQ_MODEL` env var (default `llama3-8b-8192`); implements `complete()`; under 100 lines
- [x] T018 [P] [US1] Create `phase-4-platinum/orchestrator/providers/openrouter_provider.py`: `OpenRouterProvider(BaseProvider)` that calls `openai.OpenAI(base_url="https://openrouter.ai/api/v1", api_key=OPENROUTER_API_KEY).chat.completions.create()` with `model=OPENROUTER_MODEL` env var (default `meta-llama/llama-3-70b`); implements `complete()`; under 100 lines
- [x] T019 [US1] Create `phase-4-platinum/orchestrator/brain.py`: `Brain` class; `__init__(provider=None)` reads `LLM_PROVIDER` env var, raises `ConfigurationError` if value not in `{anthropic, groq, openrouter}`, defaults to `anthropic` with warning if key missing; instantiates the correct provider; `ask(prompt, system="", max_tokens=1024) -> str` delegates to `provider.complete()`; under 150 lines
- [x] T020 [US1] Add `ConfigurationError` and `ProviderError` exception classes to `phase-4-platinum/orchestrator/brain.py`
- [x] T021 [US1] Update `phase-4-platinum/orchestrator/providers/__init__.py` to export `AnthropicProvider`, `GroqProvider`, `OpenRouterProvider`
- [x] T022 [US1] Create `phase-4-platinum/tests/test_brain.py`: unit tests using `unittest.mock.patch` — (a) `LLM_PROVIDER=anthropic` → `AnthropicProvider` instantiated; (b) `LLM_PROVIDER=groq` → `GroqProvider` instantiated; (c) `LLM_PROVIDER=openrouter` → `OpenRouterProvider` instantiated; (d) `LLM_PROVIDER=bad` → `ConfigurationError` raised; (e) missing `LLM_PROVIDER` → defaults to anthropic + emits warning

**Checkpoint**: `pytest tests/test_brain.py` passes (5 tests); `Brain(provider="groq").ask("test")` succeeds with `GROQ_API_KEY` set.

---

## Phase 4: User Story 2 — Cloud VM Running Watchdog 24/7 (Priority: P2)

**Goal**: A headless Ubuntu VM can be bootstrapped via a single script and runs the cloud agent under PM2 with auto-restart on reboot.

**Independent Test**: Run `setup_vm.sh` on a clean Ubuntu 22.04 VM → `pm2 status` shows `watchdog=online`; drop test file into vault sync path → response file appears within 60 seconds.

### Implementation for User Story 2

- [x] T023 [P] [US2] Create `phase-4-platinum/orchestrator/startup_validator.py`: `validate_startup(vault_path: Path) -> None`; checks (1) `VAULT_PATH` exists, (2) `LLM_PROVIDER` is valid, (3) `AGENT_ID` is set, (4) `In_Progress/<AGENT_ID>/` folder exists (creates if missing); writes `STARTUP_ERROR.md` to vault and calls `sys.exit(1)` on failure; under 150 lines
- [x] T024 [P] [US2] Create `phase-4-platinum/ecosystem.cloud.config.js`: PM2 ecosystem file for cloud agent; processes: `watchdog` (script: `orchestrator/watchdog_loop.py`, interpreter: `uv run python`, restart_delay: 5000, autorestart: true), `vault-sync` (script: `sync/vault_sync.sh`, cron_restart: `*/1 * * * *`, autorestart: false); env section reading from `.env`
- [x] T025 [P] [US2] Create `phase-4-platinum/ecosystem.local.config.js`: PM2 ecosystem file for local agent; same structure as cloud config but without `vault-sync` cron (local machine syncs manually or via separate cron)
- [x] T026 [US2] Create `phase-4-platinum/setup_vm.sh`: idempotent bash script that (1) checks and installs `git`, `curl`, `python3`, `nodejs`, `npm` via `apt-get`; (2) installs `pm2` globally via `npm` if not present; (3) installs `uv` via official installer if not present; (4) clones project repo to `~/personal-ai-employee` if not present; (5) runs `cd ~/personal-ai-employee/phase-4-platinum && uv sync`; (6) copies `.env.cloud.example` to `.env` if `.env` not present; (7) runs `pm2 start ecosystem.cloud.config.js && pm2 startup && pm2 save`; adds `command -v` guards for idempotency; under 100 lines
- [x] T027 [US2] Create `phase-4-platinum/orchestrator/watchdog_loop.py`: adapted from `phase-3-gold/orchestrator/watchdog_loop.py`; adds domain-aware sentinel dispatch (only starts sentinels matching `AGENT_DOMAIN`); calls `ClaimManager.reclaim_stale(vault_path)` on each loop tick; registers log sanitizer on startup; uses `startup_validator.validate_startup()`; under 200 lines

**Checkpoint**: `pm2 start ecosystem.cloud.config.js` succeeds; `pm2 status` shows both processes `online`; `pm2 stop all && pm2 start all` confirms auto-restart.

---

## Phase 5: User Story 3 — Zero-Secret Vault Sync (Priority: P2)

**Goal**: Git-based sync mirrors `AI_Employee_Vault` Markdown files between cloud and local. `.env`, `sessions/`, `cookies/`, `In_Progress/` are never committed.

**Independent Test**: Create test `.md` file in `Needs_Action/`. Run `vault_sync.sh`. Verify file is in remote repo. Verify `.env` file is NOT in `git status --porcelain` output after `git add -A`.

### Implementation for User Story 3

- [x] T028 [P] [US3] Create `phase-4-platinum/sync/.gitignore.vault`: template gitignore file for the vault repo containing: `.env`, `*.env.*`, `sessions/`, `cookies/`, `*.secret`, `*.pem`, `*.key`, `In_Progress/`, `__pycache__/`, `.venv/`, `*.pyc`
- [x] T029 [P] [US3] Create `phase-4-platinum/sync/init_vault_sync.sh`: one-time setup script that (1) runs `git init` in `VAULT_PATH` if not already a repo; (2) copies `.gitignore.vault` to `$VAULT_PATH/.gitignore`; (3) runs `git add .gitignore && git commit -m "init: vault gitignore"`; (4) adds remote `VAULT_SYNC_REMOTE`; (5) runs `git push -u origin main`; idempotent (checks `git remote -v` before adding remote)
- [x] T030 [US3] Create `phase-4-platinum/sync/vault_sync.sh`: bash script that (1) validates `VAULT_PATH` and `VAULT_SYNC_REMOTE` are set, exits 2 if not; (2) `cd $VAULT_PATH`; (3) `git add -A`; (4) `git commit --allow-empty -m "sync: $(date -u +%Y%m%dT%H%M%SZ)"`; (5) `git pull --rebase origin ${VAULT_SYNC_BRANCH:-main}` — on conflict, writes notice to `Logs/sync-conflicts.md` and runs `git rebase --abort` then exits 1; (6) `git push origin ${VAULT_SYNC_BRANCH:-main}`; (7) writes timestamp to `Logs/last-sync.txt`; under 60 lines
- [x] T031 [US3] Create `phase-4-platinum/tests/test_vault_sync.py`: test that creates a temp git repo with `.gitignore.vault`, stages `.env` and a `.md` file, runs `git status --porcelain` and asserts `.env` is not listed as staged while the `.md` file is

**Checkpoint**: `bash sync/vault_sync.sh` runs without error on a temp repo; `.env` absent from `git diff --cached`; `Logs/last-sync.txt` written.

---

## Phase 6: User Story 4 — Domain-Specialised Agents (Priority: P3)

**Goal**: Cloud agent only processes `domain: cloud` files (email triage, social draft, health check). Local agent only processes `domain: local` files (financial finalisation, WhatsApp, social post execute).

**Independent Test**: Drop `domain: cloud` file into `Needs_Action/`. Run cloud watchdog step. Verify only cloud agent claims it. Drop `domain: local` file. Verify only local agent claims it.

### Implementation for User Story 4

- [x] T032 [P] [US4] Create `phase-4-platinum/orchestrator/domain_manager.py`: `DomainManager` class; `__init__()` reads `AGENT_DOMAIN` env var; `is_mine(action_file: Path) -> bool` reads `domain` field from YAML front-matter, returns `True` if it matches `AGENT_DOMAIN`; `get_skill(task_type: str)` returns the callable skill function for the given `task_type` (raises `UnknownTaskTypeError` if not registered); `register(task_type, skill_fn)` adds a skill; under 100 lines
- [x] T033 [P] [US4] Create `phase-4-platinum/skills/triage_email.py`: `triage_email(action_file: Path, brain: Brain, vault_path: Path) -> None`; reads action file body, calls `brain.ask()` for triage decision and draft reply; writes result to `vault_path/Pending_Approval/<filename>` with YAML `domain: local`, `task_type: email_reply_execute`, `status: awaiting_approval`; under 200 lines
- [x] T034 [P] [US4] Create `phase-4-platinum/skills/draft_social_post.py`: `draft_social_post(action_file: Path, brain: Brain, vault_path: Path) -> None`; reads request body, calls `brain.ask()` for post draft; writes draft to `vault_path/Plans/<filename>` with YAML `status: draft`, `requires_approval: true`; under 200 lines
- [x] T035 [P] [US4] Create `phase-4-platinum/skills/finalize_invoice.py`: `finalize_invoice(action_file: Path, vault_path: Path) -> None`; reads Odoo invoice ID from YAML front-matter; calls Odoo XML-RPC `account.move.action_post()` to confirm draft invoice; updates action file status to `done`; under 200 lines. Uses `ODOO_URL`, `ODOO_DB`, `ODOO_USERNAME`, `ODOO_PASSWORD` from `.env` (local only — must NOT be present on cloud `.env.cloud.example`)
- [x] T036 [P] [US4] Create `phase-4-platinum/skills/execute_social_post.py`: `execute_social_post(action_file: Path, vault_path: Path) -> None`; reads post content and target platform from YAML front-matter; placeholder implementation that logs "MCP social post tool called" (full MCP wiring deferred to Platinum+); moves file to `Done/`; under 150 lines
- [x] T037 [US4] Update `phase-4-platinum/orchestrator/watchdog_loop.py`: add `DomainManager` initialisation at startup; register all four skills; in the file-scan loop, call `domain_manager.is_mine(file)` before attempting any claim; log skipped files at DEBUG level

**Checkpoint**: With `AGENT_DOMAIN=cloud` set, dropping a `domain: local` file into `Needs_Action/` produces no claim attempt in the log. With `AGENT_DOMAIN=local`, a `domain: cloud` file is skipped.

---

## Phase 7: User Story 5 — Claim-by-Move Delegation Protocol (Priority: P3)

**Goal**: No two agents can process the same ActionFile. Atomic claim via `os.rename()`. Stale claims auto-reclaimed after TTL. Heartbeat proves liveness.

**Independent Test**: Simulate two concurrent `try_claim()` calls on the same file. Verify exactly one returns `True`. Simulate crash (delete `.heartbeat`). Verify `reclaim_stale()` moves file back to `Needs_Action/`.

### Implementation for User Story 7

- [x] T038 [US5] Create `phase-4-platinum/orchestrator/claim_manager.py`: `ClaimManager` class:
  - `__init__(vault_path, agent_id, claim_ttl_minutes, heartbeat_interval)` — reads from env vars with defaults
  - `try_claim(action_file: Path) -> bool` — (1) reads `domain` field; (2) calls `os.rename(action_file, in_progress_path)` in try/except `FileNotFoundError`; (3) on success: calls `frontmatter_utils.write_frontmatter()` to set `status: in_progress`, `claimed_by`, `claimed_at`; (4) starts heartbeat background thread; returns `True`; on `FileNotFoundError` returns `False`
  - `release(action_file: Path, outcome: str) -> None` — moves file to `Done/`, `Pending_Approval/`, or `Logs/` based on `outcome`; updates YAML `status` and `completed_at`; stops heartbeat thread
  - `reclaim_stale(vault_path: Path) -> list[Path]` — scans `In_Progress/*/` dirs; checks `.heartbeat` mtime; moves stale files back to `Needs_Action/`; returns list of reclaimed files
  - Under 200 lines
- [x] T039 [US5] Create `phase-4-platinum/orchestrator/heartbeat.py`: `HeartbeatThread(threading.Thread)` class; `run()` loop writes `str(time.time())` to `.heartbeat` file every `HEARTBEAT_INTERVAL` seconds; `stop()` sets stop event and joins; under 80 lines
- [x] T040 [US5] Update `phase-4-platinum/orchestrator/watchdog_loop.py`: instantiate `ClaimManager` at startup; in file-scan loop after `domain_manager.is_mine()` check, call `claim_manager.try_claim()`; on claim success, dispatch to registered skill; on completion, call `claim_manager.release()`; call `claim_manager.reclaim_stale()` at start of each loop tick
- [x] T041 [US5] Create `phase-4-platinum/tests/test_claim_manager.py`: tests — (a) `try_claim()` returns `True` and file moves to `In_Progress/`; (b) second `try_claim()` on same file returns `False`; (c) `reclaim_stale()` moves file back when `.heartbeat` is older than TTL; (d) heartbeat file written and updated; (e) `release(outcome="done")` moves file to `Done/`; (f) `release(outcome="pending_approval")` moves file to `Pending_Approval/`

**Checkpoint**: `pytest tests/test_claim_manager.py` passes (6 tests); `os.rename()` atomicity confirmed across two threads in test (f).

---

## Phase 8: Platinum Verification (End-to-End Handoff Test)

**Goal**: Verify the complete hand-off chain: Email arrives (Cloud/Groq) → plan drafted (vault sync) → human approval (Local/Obsidian) → execution (Local/Claude).

**Independent Test**: `pytest tests/test_handoff.py` passes in under 10 seconds with mocked Brain and mocked MCP.

### Implementation for Phase 8

- [x] T042 Create `phase-4-platinum/tests/test_handoff.py`: integration test simulating the full hand-off flow using `vault_dir` fixture and `mock_brain`:
  1. Write `Needs_Action/test_email_001.md` with `task_type: email_triage, domain: cloud, status: pending`
  2. Instantiate cloud `ClaimManager` + `DomainManager(domain="cloud")` + `Brain(mock)` + run one watchdog step
  3. Assert `Pending_Approval/test_email_001.md` exists with `domain: local`
  4. Simulate human approval: copy file to `Approved/test_email_001.md` with `status: approved`
  5. Instantiate local `ClaimManager` + `DomainManager(domain="local")` + run one local watchdog step
  6. Assert file exists in `Done/test_email_001.md` with `status: done`
- [x] T043 Create `phase-4-platinum/quickstart_validation.sh`: bash script that echoes each quickstart.md step with `[PASS/FAIL]` output; used for smoke-testing a live deployment; under 60 lines
- [x] T044 [P] Update `AI_Employee_Vault/.gitignore` (root vault file): add `In_Progress/`, `sessions/`, `cookies/`, `*.secret` if not already present
- [x] T045 [P] Create `phase-4-platinum/README.md` (minimal): one-paragraph purpose statement + link to `quickstart.md` + link to `specs/006-platinum-multi-model/`

**Checkpoint**: `pytest tests/test_handoff.py` passes; `quickstart_validation.sh` produces no `[FAIL]` lines on a configured machine.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [x] T046 [P] Review all `phase-4-platinum/` Python files for 200-line limit; split any that exceed it following the phase-3-gold pattern of extracting helpers
- [x] T047 [P] Add `LLM_PROVIDER` and new Platinum dependencies to `CLAUDE.md` "Active Technologies" section
- [x] T048 [P] Verify `phase-4-platinum/.env.cloud.example` has NO Odoo credentials, NO `ANTHROPIC_API_KEY`, NO WhatsApp session references
- [x] T049 Perform end-to-end smoke test per `quickstart.md` on local machine with `LLM_PROVIDER=anthropic`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 completion — blocks all user stories
- **US1 Brain (Phase 3)**: Depends on Phase 2 (needs `base_provider.py`)
- **US2 Cloud VM (Phase 4)**: Depends on US1 (watchdog calls Brain)
- **US3 Vault Sync (Phase 5)**: Independent of US1/US2 — can run in parallel with Phase 3
- **US4 Domain Skills (Phase 6)**: Depends on US1 (Brain) + US5 (ClaimManager)
- **US5 Claim Protocol (Phase 7)**: Depends on Phase 2 (frontmatter_utils) — can start after Phase 2
- **Verification (Phase 8)**: Depends on all US1–US5 complete
- **Polish (Phase 9)**: Depends on Phase 8

### User Story Dependencies

```
Phase 1 (Setup)
    └── Phase 2 (Foundational)
            ├── Phase 3 [US1 Brain] ─────────────────────┐
            │       └── Phase 4 [US2 Cloud VM]            │
            ├── Phase 5 [US3 Vault Sync] (parallel to US1)│
            └── Phase 7 [US5 Claim Protocol] ─────────────┤
                        └── Phase 6 [US4 Domain Skills] ──┤
                                                           └── Phase 8 (Verification)
                                                                    └── Phase 9 (Polish)
```

### Parallel Opportunities

- T005, T006, T007, T008 — all Phase 1, different files, run in parallel
- T016, T017, T018 — three providers, different files, run in parallel
- T028, T029 — vault sync init scripts, different files, run in parallel
- T033, T034, T035, T036 — four domain skills, different files, run in parallel
- T023, T024, T025 — PM2 configs + startup_validator, different files, run in parallel
- T046, T047, T048 — polish tasks, different files, run in parallel

---

## Parallel Example: User Story 1 (Brain)

```bash
# Run all three provider implementations in parallel:
Task T016: anthropic_provider.py
Task T017: groq_provider.py
Task T018: openrouter_provider.py

# Then T019 (brain.py) and T020 (exceptions) depend on T016–T018 completing
```

## Parallel Example: User Story 4 (Domain Skills)

```bash
# All four skills are independent files:
Task T033: triage_email.py
Task T034: draft_social_post.py
Task T035: finalize_invoice.py
Task T036: execute_social_post.py
```

---

## Implementation Strategy

### MVP First (User Story 1 Only — Brain toggle)

1. Complete Phase 1: Setup (T001–T008)
2. Complete Phase 2: Foundational (T009–T015)
3. Complete Phase 3: US1 Brain (T016–T022)
4. **STOP and VALIDATE**: `pytest tests/test_brain.py` passes; `Brain(provider="groq").ask("hello")` returns response
5. Demo: Swap `LLM_PROVIDER=groq` ↔ `anthropic` with zero code changes

### Incremental Delivery

1. MVP: Phase 1 + 2 + 3 → LLM provider toggle working
2. Add Phase 4 (Cloud VM) → always-on watchdog
3. Add Phase 5 (Vault Sync) → cloud↔local file mirror
4. Add Phase 7 (Claim Protocol) → collision-safe task claiming
5. Add Phase 6 (Domain Skills) → specialised agent capabilities
6. Phase 8 (Verification) → end-to-end handoff confirmed
7. Phase 9 (Polish) → production-ready

### Total Task Count

| Phase | Count | Story |
|-------|-------|-------|
| Phase 1: Setup | 8 | — |
| Phase 2: Foundational | 7 | — |
| Phase 3: US1 Brain | 7 | US1 |
| Phase 4: US2 Cloud VM | 5 | US2 |
| Phase 5: US3 Vault Sync | 4 | US3 |
| Phase 6: US4 Domain Skills | 6 | US4 |
| Phase 7: US5 Claim Protocol | 4 | US5 |
| Phase 8: Verification | 4 | — |
| Phase 9: Polish | 4 | — |
| **Total** | **49** | |

---

## Notes

- [P] tasks = different files, no blocking dependencies between them
- [Story] label maps task to spec.md user story for traceability
- 200-line limit enforced — T046 is a post-implementation check
- All tasks in `/phase-4-platinum/` except T044 (vault gitignore) and T047 (CLAUDE.md)
- `In_Progress/` folder excluded from vault Git sync (transient state)
- Cloud `.env.cloud.example` must NEVER contain Odoo/WhatsApp/Anthropic credentials
