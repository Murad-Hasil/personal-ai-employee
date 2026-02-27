# Tasks: Phase 1 — Bronze Tier (Foundation)

**Feature**: `001-phase-1-bronze`
**Input**: Design documents from `/specs/001-phase-1-bronze/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/file-contracts.md ✅, quickstart.md ✅

**Organization**: Tasks grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no shared state dependencies)
- **[Story]**: User story this task belongs to (US1, US2, US3)
- Exact file paths included in every description

---

## Phase 1: Setup (Project Scaffold)

**Purpose**: Initialize the Python project environment under `phase-1-bronze/`. All subsequent
phases depend on this scaffold being in place.

- [x] T001 Run `uv init --python 3.12` inside `phase-1-bronze/` to create `pyproject.toml` and `.python-version` (pins to 3.12)
- [x] T002 Run `uv python pin 3.12` inside `phase-1-bronze/` to write `.python-version` file with content `3.12`
- [x] T003 Run `uv add anthropic watchdog python-dotenv` to add runtime dependencies to `phase-1-bronze/pyproject.toml`
- [x] T004 Run `uv add --dev pytest` to add pytest as a dev dependency in `phase-1-bronze/pyproject.toml`
- [x] T005 Create `phase-1-bronze/.env.example` with the following content (no real values — template only):
  ```
  # Personal AI Employee — Phase 1 Bronze
  # Copy to .env and fill real values. NEVER commit .env.
  VAULT_PATH=/absolute/path/to/AI_Employee_Vault
  DROP_FOLDER_PATH=/absolute/path/to/drop-folder
  ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE
  DRY_RUN=false
  ```
- [x] T006 Create or update `phase-1-bronze/.gitignore` to include: `.env`, `*.env`, `.env.*`, `!.env.example`, `__pycache__/`, `.venv/`, `*.pyc`, `uv.lock` (only if not committed)
- [x] T007 Create directory structure: `phase-1-bronze/orchestrator/`, `phase-1-bronze/orchestrator/prompts/`, `phase-1-bronze/sentinels/` using `os.makedirs` or filesystem tool — these directories must exist before any source files are placed in them
- [x] T008 Create empty `phase-1-bronze/orchestrator/__init__.py` and `phase-1-bronze/sentinels/__init__.py` so Python treats them as packages

**Checkpoint**: `uv run python --version` inside `phase-1-bronze/` returns `Python 3.12.x`; `pyproject.toml` lists `anthropic`, `watchdog`, `python-dotenv`; `.env.example` exists.

---

## Phase 2: Foundational (Vault Infrastructure — Blocking Prerequisite)

**Purpose**: Core vault file I/O utilities and log infrastructure. All three user story
implementations depend on `vault.py` being in place before coding sentinels or orchestrator logic.

**⚠️ CRITICAL**: Phase 3, 4, and 5 cannot begin until `vault.py` is complete and verified.

- [x] T009 Create `phase-1-bronze/orchestrator/vault.py` with the `Vault` class containing these methods:
  - `__init__(self, vault_path: str)` — store `self.path = Path(vault_path)`; verify path exists
  - `list_pending_tasks(self) -> list[Path]` — glob `Needs_Action/*.` excluding `*.meta.md`; sort by `arrived_at` in sidecar YAML (FIFO); fallback to `os.path.getmtime` if sidecar missing
  - `read_task(self, path: Path) -> str` — read task file text; read companion `<filename>.meta.md` sidecar text; return concatenation formatted as `TASK FILE: {filename}\n\n{task_content}\n\nMETADATA:\n{sidecar_content}`
  - `complete_task(self, path: Path, decision: dict) -> None` — append `## AI Employee Outcome` section to task file; update sidecar `status: Done`; recreate `Done/` if absent (`os.makedirs(exist_ok=True)`); move task file and sidecar to `Done/` via `shutil.move()`
  - `update_dashboard(self, pending: int, done: int) -> None` — atomic write: build full Dashboard.md string with updated Status table; write to `Dashboard.tmp.md`; `os.fsync()`; `os.replace()` to `Dashboard.md`; use ISO 8601 UTC timestamp for `Last Updated` and `Last Loop Run`
  - `log(self, script: str, step: str, file: str, msg: str, level: str = "INFO") -> None` — determine log file: `watcher.log` if script contains "sentinel", else `loop.log`; open in append mode (`'a'`); write line: `[{ISO_UTC}] [{level}] {script} | STEP: {step} | FILE: {file} | MSG: {msg}\n`
  - Dashboard.md template to use in `update_dashboard()` (exact format required by Contract 4):
    ```markdown
    # AI Employee Dashboard

    **Last Updated**: {last_updated}

    ## Status

    | Metric | Value |
    |--------|-------|
    | Pending Tasks | {pending} |
    | Completed Tasks | {done} |
    | Last Loop Run | {last_updated} |
    | Last Briefing | Never |

    ## Bank Balance

    > 💰 **Not connected** — update manually or connect accounting integration in Phase 3.

    ## Pending Messages

    > 📬 **Not connected** — Email/LinkedIn integration available in Phase 2.

    ## Active Projects

    > *(Update manually in Business_Goals.md — Brain reads this for context)*
    ```
  - Outcome note format to append in `complete_task()` (exact format required by Contract 3):
    ```markdown

    ---

    ## AI Employee Outcome

    **Processed at**: {iso_utc}
    **Decision**: {decision['action']}
    **Confidence**: {decision['confidence']}

    {decision['outcome_note']}
    ```

**Checkpoint**: `from orchestrator.vault import Vault` imports without error in `phase-1-bronze/`; all 6 methods are defined with correct signatures.

---

## Phase 3: User Story 1 — Vault Ready to Receive Work (Priority: P1) 🎯 MVP

**Goal**: Create the idempotent `vault_setup.py` script that initializes all 9 canonical
vault folders and 3 seed documents under `$VAULT_PATH`. Running it multiple times must not
overwrite existing content.

**Independent Test**: Run `uv run python orchestrator/vault_setup.py` from `phase-1-bronze/`.
Verify all 9 folders (`Inbox`, `Needs_Action`, `Plans`, `Approved`, `Rejected`, `Done`, `Logs`,
`Accounting`, `Briefings`) exist under `$VAULT_PATH`; verify `Dashboard.md`,
`Company_Handbook.md`, and `Business_Goals.md` exist with placeholder content.
Run it a second time — confirm no error and no overwrite.

### Implementation for User Story 1

- [x] T010 [US1] Create `phase-1-bronze/orchestrator/vault_setup.py` with the following logic:
  - Load `VAULT_PATH` from environment via `python-dotenv`; raise `EnvironmentError` with clear message if unset or empty
  - Define `CANONICAL_FOLDERS = ["Inbox", "Needs_Action", "Plans", "Approved", "Rejected", "Done", "Logs", "Accounting", "Briefings"]`
  - Loop: `for folder in CANONICAL_FOLDERS: os.makedirs(os.path.join(vault_path, folder), exist_ok=True)` — print `[INFO] Creating vault folder: {folder}/  ✓` for each
  - For each seed document, check `if not os.path.exists(path):` before writing — NEVER overwrite existing files
  - Create `Dashboard.md` only if absent — use exact content from plan.md Step 2 Dashboard template
  - Create `Company_Handbook.md` only if absent — use exact content from plan.md Step 2 Company_Handbook template
  - Create `Business_Goals.md` only if absent — use exact content from plan.md Step 2 Business_Goals template
  - Print `[INFO] Creating {filename}  ✓` for each document written; print `[INFO] {filename} already exists — skipping` if file exists
  - Print `[INFO] Vault initialization complete.` at end of successful run
  - Add `if __name__ == "__main__": main()` guard so it runs as a script

- [x] T011 [US1] Verify `Dashboard.md` seed content includes all required sections: `# AI Employee Dashboard`, Status table with `Pending Tasks`, `Completed Tasks`, `Last Loop Run`, `Last Briefing` rows; `## Bank Balance` section; `## Pending Messages` section; `## Active Projects` section — all with placeholder text matching plan.md exactly

- [x] T012 [US1] Verify `Company_Handbook.md` seed content includes: `# Company Handbook — Rules of Engagement` heading; `## File Naming Conventions` section; `## Folder Routing Rules` table listing all 9 canonical folders with their purposes; `## Task Lifecycle` section showing `Pending → In_Progress → Done`

- [x] T013 [US1] Verify `Business_Goals.md` seed content includes: `# Business Goals` heading; `## Strategic Objectives` section with placeholder checkbox goals; `## Active Projects` section; `## Key Metrics to Track` section — all marked for manual population by owner

**Checkpoint (US1)**: Run `uv run python orchestrator/vault_setup.py` → 9 folders + 3 docs created. Run again → 0 overwrites, 0 errors. `ls $VAULT_PATH` shows all 12 expected entries.

---

## Phase 4: User Story 2 — File System Sentinel (Priority: P2)

**Goal**: Build `file_system_sentinel.py` — a watchdog-based sentinel that monitors a drop
folder, moves any new file to `Needs_Action/`, and creates a YAML front-matter `.meta.md`
sidecar. Uses `on_closed()` + 1-second debounce to guarantee atomic file detection.

**Independent Test**: Start sentinel in one terminal. In another, copy any file to `$DROP_FOLDER_PATH`.
Within 5 seconds: (1) drop folder is empty, (2) file appears in `$VAULT_PATH/Needs_Action/`,
(3) `<filename>.meta.md` appears with all 7 required YAML fields, (4) `Logs/watcher.log`
shows an `[INFO]` entry. Drop folder auto-creates if absent at startup.

### Implementation for User Story 2

- [x] T014 [US2] Create `phase-1-bronze/sentinels/file_system_sentinel.py` with these imports and constants:
  ```python
  import os, time, shutil, mimetypes, logging
  from datetime import datetime, timezone
  from pathlib import Path
  from watchdog.observers import Observer
  from watchdog.events import FileSystemEventHandler
  from dotenv import load_dotenv
  ```
  - Define `COOLDOWN = 1.0` (debounce seconds)

- [x] T015 [US2] Implement `DropFolderHandler(FileSystemEventHandler)` class in `phase-1-bronze/sentinels/file_system_sentinel.py`:
  - `__init__(self, vault_path: str, drop_folder: str, cooldown: float = COOLDOWN)` — store paths; init `self._recent: dict[str, float] = {}`
  - `on_closed(self, event)` — guard: return if `event.is_directory` or `event.is_synthesized`; apply debounce: `now = time.time(); if now - self._recent.get(path, 0) < self._cooldown: return; self._recent[path] = now`; call `self._move_to_needs_action(event.src_path)`
  - `_move_to_needs_action(self, src_path: str)` — implement full pipeline:
    1. `src = Path(src_path)` — verify file still exists (skip if already moved)
    2. Determine destination: check if `needs_action / src.name` exists; if collision: `stem + "_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + suffix`; set `collision_resolved = True`
    3. `file_type = mimetypes.guess_type(src.name)[0] or "application/octet-stream"`
    4. `empty_file = src.stat().st_size == 0`
    5. `shutil.move(str(src), str(dest))` — move file to `Needs_Action/`
    6. Write sidecar `.meta.md` at `needs_action / (dest.name + ".meta.md")` with YAML front-matter format (see T016)
    7. Log to `Logs/watcher.log`: `[{UTC}] [INFO] file_system_sentinel | STEP: watch | FILE: {dest.name} | MSG: file received, moved to Needs_Action/`
    8. On `PermissionError`: log `[ERROR]` to `watcher.log`; do NOT move file; leave in drop folder

- [x] T016 [US2] Implement sidecar `.meta.md` writer in `phase-1-bronze/sentinels/file_system_sentinel.py` — the sidecar file content must be:
  ```markdown
  ---
  source: {absolute_src_path}
  arrived_at: {UTC ISO 8601 e.g. 2026-02-19T14:30:00Z}
  file_type: {MIME type}
  status: Pending
  empty_file: {true|false}
  collision_resolved: {true|false}
  original_name: {original filename before collision suffix}
  ---

  # Metadata: {dest.name}

  Auto-generated by file_system_sentinel on arrival.
  ```
  All 7 YAML fields required per data-model.md Entity 3 (MetadataSidecar). Write file using `open(sidecar_path, 'w', encoding='utf-8')`.

- [x] T017 [US2] Implement `main()` function in `phase-1-bronze/sentinels/file_system_sentinel.py`:
  - `load_dotenv()` — load `.env` from `phase-1-bronze/` directory (use `dotenv_path=Path(__file__).parent.parent / ".env"`)
  - Validate `VAULT_PATH` and `DROP_FOLDER_PATH` from `os.environ`; raise `EnvironmentError` with actionable message if missing
  - `os.makedirs(drop_folder_path, exist_ok=True)` — auto-create drop folder
  - Ensure `Logs/` folder exists in vault: `os.makedirs(Path(vault_path) / "Logs", exist_ok=True)`
  - Print startup log: `[INFO] file_system_sentinel | STEP: init | FILE: none | MSG: Drop folder verified at {drop_folder_path}`
  - Print watch log: `[INFO] file_system_sentinel | STEP: watch | FILE: none | MSG: Watching {drop_folder_path} — press Ctrl+C to stop`
  - Instantiate `Observer()`, schedule `DropFolderHandler`, call `observer.start()`
  - Install `signal.signal(signal.SIGTERM, ...)` handler: call `observer.stop(); observer.join()`
  - Block on `observer.join()` in try/except `KeyboardInterrupt` — on interrupt: `observer.stop(); observer.join(); print("[INFO] Sentinel stopped cleanly")`
  - Add `if __name__ == "__main__": main()` guard

- [x] T018 [US2] Implement log writer helper function `_append_log(log_path: Path, script: str, step: str, file: str, msg: str, level: str = "INFO")` in `phase-1-bronze/sentinels/file_system_sentinel.py`:
  - Construct line: `[{datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}] [{level}] {script} | STEP: {step} | FILE: {file} | MSG: {msg}\n`
  - Open `log_path` in append mode `('a', encoding='utf-8')`; write line; flush

**Checkpoint (US2)**: `uv run python sentinels/file_system_sentinel.py` starts without error. Dropping a file into `$DROP_FOLDER_PATH` causes it to appear in `Needs_Action/` within 5 seconds. Sidecar has all 7 YAML fields. `Logs/watcher.log` shows `[INFO]` entry.

---

## Phase 5: User Story 3 — Minimal Ralph Wiggum Loop (Priority: P3)

**Goal**: Implement the Brain (Claude API wrapper), HITL stub, action dispatcher, system
prompt, and master orchestrator loop that reads a task from `Needs_Action/`, calls Claude for
a structured JSON decision, and moves the task to `Done/` with an outcome note appended.
Updates `Dashboard.md` atomically after each task processed.

**Independent Test**: Place a `.md` file in `$VAULT_PATH/Needs_Action/` manually (with a
companion `.meta.md`). Run `uv run python orchestrator/orchestrator.py`. Confirm file moves
to `Done/` with `## AI Employee Outcome` section appended. `Dashboard.md` shows `Pending Tasks: 0`.
`Logs/loop.log` shows all 5 steps (`watch`, `read`, `decide`, `act`, `write`) with `[INFO]`.

### Implementation for User Story 3

- [x] T019 [US3] Create `phase-1-bronze/orchestrator/prompts/system.md` with the following exact content (Brain system prompt loaded at runtime by `brain.py`):
  ```markdown
  You are the Brain of a Personal AI Employee. You process incoming task files
  and decide what action to take.

  IMPORTANT: You MUST respond with valid JSON only. No text before or after the JSON object.

  Decision schema:
  {
    "action": "move_to_done",
    "sensitive": false,
    "tool": null,
    "tool_params": {},
    "outcome_note": "<plain English summary of what you did and why, 1-3 sentences>",
    "confidence": "high | medium | low"
  }

  Rules:
  - Phase 1 only supports action: "move_to_done"
  - Set sensitive: false for all Phase 1 tasks
  - Set confidence: "low" if the task is ambiguous or you cannot determine what it is
  - outcome_note must be written in plain English for the business owner to read in Obsidian
  - outcome_note should summarize: what the file was, what you decided, any follow-up needed
  ```

- [x] T020 [US3] Create `phase-1-bronze/orchestrator/brain.py` with:
  - Imports: `import anthropic, json, os` from `pathlib import Path`
  - `load_system_prompt() -> str` — read `Path(__file__).parent / "prompts" / "system.md"` and return contents; raise `FileNotFoundError` with helpful message if missing
  - `reason(task_content: str) -> dict` — instantiate `anthropic.Anthropic()` (reads `ANTHROPIC_API_KEY` from env); call `client.messages.create(model="claude-sonnet-4-5-20250929", max_tokens=1024, system=load_system_prompt(), messages=[{"role": "user", "content": task_content}])`; extract `raw = response.content[0].text.strip()`; parse `decision = json.loads(raw)`; return `decision` — let `json.JSONDecodeError` and API exceptions propagate to caller

- [x] T021 [US3] Create `phase-1-bronze/orchestrator/hitl.py` with:
  - `is_sensitive(decision: dict) -> bool` — return `decision.get("sensitive", False)` — Phase 1 stub: always returns `False` for well-formed decisions
  - Module docstring: `"""HITL gate — Phase 1 stub. Phase 2+ will check mcp-tool-registry for sensitive action classification."""`

- [x] T022 [US3] Create `phase-1-bronze/orchestrator/actions.py` with:
  - Imports: `from pathlib import Path`
  - `execute(decision: dict, task_path: Path, vault) -> str` — check `action = decision.get("action")`; if `action == "move_to_done"`: call `vault.complete_task(task_path, decision)`; return `"moved_to_done"`; else: call `vault.log("orchestrator", "act", str(task_path.name), f"unsupported action: {action}", "WARN")`; return `"unsupported"`

- [x] T023 [US3] Create `phase-1-bronze/orchestrator/orchestrator.py` (master loop entry point, ≤200 lines) with:
  - Imports: `import os, json` from `pathlib import Path`; `from dotenv import load_dotenv`; `from orchestrator import brain, vault as vault_module, hitl, actions`; `from orchestrator.vault import Vault`
  - `run() -> None` function implementing the full 6-step loop per plan.md Step 4e exactly:
    1. `load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")`; validate `VAULT_PATH` env var
    2. Instantiate `vault = Vault(os.environ["VAULT_PATH"])`
    3. `dry_run = os.getenv("DRY_RUN", "false").lower() == "true"`
    4. **WATCH**: `vault.log("orchestrator", "watch", "none", "loop started", "INFO")`; `tasks = vault.list_pending_tasks()`
    5. If `not tasks`: `vault.log(...)` "no tasks found — exiting"; return
    6. `task = tasks[0]`; log `f"{len(tasks)} pending task(s) found"`
    7. **READ**: `content = vault.read_task(task)`; log `f"task loaded, {len(content)} bytes"`
    8. **DECIDE**: try `decision = brain.reason(content)` except `(json.JSONDecodeError, Exception) as e`: log ERROR `f"brain error: {e}"`; return
    9. If `decision.get("confidence") == "low"`: log WARN "confidence=low — leaving task"; return
    10. Log `f"decision={decision['action']} confidence={decision['confidence']}"`
    11. **GATE**: if `hitl.is_sensitive(decision)`: log WARN "HITL required — not supported in Phase 1"; return
    12. **ACT**: if `dry_run`: log INFO `f"DRY_RUN: would execute {decision['action']}"`; return
    13. `result = actions.execute(decision, task, vault)`; log `result`
    14. **WRITE**: count `pending = len(vault.list_pending_tasks())`; count `done` files in `Done/`; `vault.update_dashboard(pending, done)`; log dashboard updated
  - `if __name__ == "__main__": run()` guard

**Checkpoint (US3)**: `DRY_RUN=true uv run python orchestrator/orchestrator.py` runs to completion; `Logs/loop.log` shows "DRY_RUN: would execute move_to_done". Live run moves task to `Done/` with outcome note; Dashboard updated.

---

## Phase 6: Manual Integration Test (Quickstart Validation)

**Purpose**: End-to-end verification per `quickstart.md` Step 5 — the acceptance gate for the
entire Phase 1 implementation.

**⚠️ PREREQUISITE**: Phases 1–5 must all be complete. `.env` must be configured with real values.

- [x] T024 Configure `phase-1-bronze/.env` by copying `.env.example` and populating `VAULT_PATH`, `DROP_FOLDER_PATH`, and `ANTHROPIC_API_KEY` with real values (do not commit `.env`)

- [x] T025 Run `uv run python orchestrator/vault_setup.py` from `phase-1-bronze/` — verify output matches quickstart.md Step 3 expected output: 9 folder lines + 3 document lines + "Vault initialization complete." — verify all 12 entries present with `ls $VAULT_PATH`

- [x] T026 Open a terminal, run `uv run python sentinels/file_system_sentinel.py` — verify startup messages: "Drop folder verified" and "Watching … press Ctrl+C to stop" appear within 3 seconds

- [x] T027 In a second terminal, create test file and drop it:
  ```bash
  cat > /tmp/test_task.md << 'EOF'
  # Test Task
  This is a test task for the Personal AI Employee Phase 1 loop verification.
  Please acknowledge receipt, summarize what you see, and confirm this can be filed to Done.
  EOF
  cp /tmp/test_task.md $DROP_FOLDER_PATH/test_task.md
  ```
  Verify within 5 seconds: `ls $VAULT_PATH/Needs_Action/` shows `test_task.md` AND `test_task.md.meta.md`; drop folder is empty

- [x] T028 Verify `test_task.md.meta.md` content: all 7 YAML fields present (`source`, `arrived_at`, `file_type`, `status: Pending`, `empty_file: false`, `collision_resolved: false`, `original_name: test_task.md`); `arrived_at` is a valid ISO 8601 UTC timestamp

- [ ] T029 Run `DRY_RUN=true uv run python orchestrator/orchestrator.py` — verify `Logs/loop.log` shows "DRY_RUN: would execute move_to_done" — verify `test_task.md` is still in `Needs_Action/` (not moved)

- [ ] T030 Run `uv run python orchestrator/orchestrator.py` (live) — verify all 5 log steps appear in output: `watch`, `read`, `decide`, `act`, `write` all at `[INFO]` level

- [ ] T031 Verify completion state:
  - `ls $VAULT_PATH/Done/` shows `test_task.md` AND `test_task.md.meta.md`
  - `ls $VAULT_PATH/Needs_Action/` is empty (no task files)
  - `tail -20 $VAULT_PATH/Done/test_task.md` shows `## AI Employee Outcome` section with `**Decision**: move_to_done` and Claude-written `outcome_note`
  - `grep "Pending Tasks" $VAULT_PATH/Dashboard.md` shows `| Pending Tasks | 0 |`
  - `grep "Completed Tasks" $VAULT_PATH/Dashboard.md` shows `| Completed Tasks | 1 |`

- [ ] T032 Verify logs are clean:
  - `cat $VAULT_PATH/Logs/watcher.log` — contains `[INFO]` entry for `test_task.md`; no `[ERROR]` lines
  - `cat $VAULT_PATH/Logs/loop.log` — contains clean `[INFO]` entries for all 6 loop steps; no `[ERROR]` lines

- [x] T033 Verify idempotency: run `uv run python orchestrator/vault_setup.py` again — all folders/docs already exist → 0 overwrites, 0 errors, all "skipping" messages

**Checkpoint (Integration)**: All 7 acceptance criteria from plan.md Step 5 pass:
- ✅ File in `Needs_Action/` within 5 seconds
- ✅ `.meta.md` with all required YAML fields
- ✅ Task in `Done/` with `## AI Employee Outcome` section
- ✅ `Dashboard.md` shows `Pending Tasks: 0`, `Completed Tasks: 1`
- ✅ `watcher.log` has `[INFO]` entry for received file
- ✅ `loop.log` has entries for all 6 steps
- ✅ No `[ERROR]` lines in either log

---

## Phase 7: Polish & Cross-Cutting Concerns

- [x] T034 [P] Verify `phase-1-bronze/orchestrator/vault.py` is ≤ 200 lines (hard constraint from plan.md); refactor helper functions if over limit
- [x] T035 [P] Verify `phase-1-bronze/sentinels/file_system_sentinel.py` is ≤ 200 lines; refactor if over limit
- [x] T036 [P] Verify `phase-1-bronze/orchestrator/orchestrator.py` is ≤ 200 lines; refactor if over limit
- [x] T037 Verify no secrets or API keys are hardcoded anywhere in source files — run `grep -r "sk-ant-" phase-1-bronze/` and confirm 0 results
- [x] T038 Verify `phase-1-bronze/.env` is listed in `.gitignore` — run `git check-ignore -v phase-1-bronze/.env` and confirm it is ignored
- [x] T039 [P] Verify `phase-1-bronze/.env.example` is committed to git and contains no real values

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: Requires Phase 1 complete — BLOCKS Phases 3, 4, 5
- **Phase 3 (US1 — Vault Setup)**: Requires Phase 2 — no dependency on Phase 4 or 5
- **Phase 4 (US2 — Sentinel)**: Requires Phase 2 — no dependency on Phase 3 or 5
- **Phase 5 (US3 — Loop)**: Requires Phase 2 — depends on sentinel contract (Phase 4 sidecar format)
- **Phase 6 (Integration Test)**: Requires Phases 1–5 all complete + `.env` configured
- **Phase 7 (Polish)**: Requires Phase 6 passing

### User Story Dependencies

- **US1 (P1 — Vault Ready)**: Depends only on Phase 2 (vault.py) — independently testable
- **US2 (P2 — Sentinel)**: Depends only on Phase 2 (vault.py for log writes) — independently testable; can develop in parallel with US1
- **US3 (P3 — Loop)**: Depends on Phase 2 (vault.py) and reads sidecar format defined in US2/Phase 4; develop after US2 sidecar contract is stable

### Within Each Phase

- Phase 1: T001→T002→T003→T004 must be sequential (uv init before add); T005–T008 can follow in any order
- Phase 2: T009 is a single atomic deliverable; all 6 methods can be written in any order within the class
- Phase 3: T010→T011→T012→T013 (verify content after writing vault_setup.py)
- Phase 4: T014→T015→T016→T017→T018 (class before methods; methods before main)
- Phase 5: T019→T020→T021→T022→T023 (system prompt before brain; hitl + actions before orchestrator)
- Phase 6: T024→T025→T026→T027→T028→T029→T030→T031→T032→T033 (strictly sequential manual test)

### Parallel Opportunities Within a Phase

```
# Phase 1 parallel group (after T001-T004):
T005 [P] Create .env.example
T006 [P] Create .gitignore
T007 [P] Create directory structure
T008 [P] Create __init__.py files

# Phase 3 + Phase 4 parallel (both depend only on Phase 2):
Phase 3: T010-T013  ←→  Phase 4: T014-T018 (develop simultaneously)

# Phase 7 parallel group:
T034 [P] Verify vault.py line count
T035 [P] Verify sentinel line count
T036 [P] Verify orchestrator line count
T039 [P] Verify .env.example committed
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T008)
2. Complete Phase 2: Foundational vault.py (T009)
3. Complete Phase 3: User Story 1 — vault_setup.py (T010–T013)
4. **STOP and VALIDATE**: `uv run python orchestrator/vault_setup.py` creates all 9 folders + 3 docs
5. Phase 1 MVP is functional — vault is ready to receive work

### Incremental Delivery

1. Setup + Foundational → Environment ready (Phases 1–2)
2. Add US1 (vault_setup.py) → Vault initialized — independently testable (Phase 3)
3. Add US2 (sentinel) → Files auto-detected and routed — independently testable (Phase 4)
4. Add US3 (loop + brain) → End-to-end autonomous processing — independently testable (Phase 5)
5. Run integration test → Full Phase 1 proof-of-concept validated (Phase 6)

### Single-Developer Execution Order

```
Phase 1 (Setup) → Phase 2 (vault.py) → Phase 3 (US1) [validate] →
Phase 4 (US2) [validate] → Phase 5 (US3) [validate] → Phase 6 (Integration) → Phase 7 (Polish)
```

---

## Summary

| Phase | Tasks | Story | Parallel? |
|-------|-------|-------|-----------|
| Phase 1: Setup | T001–T008 | — | T005–T008 parallelizable |
| Phase 2: Foundational | T009 | — | Single class; methods parallelizable internally |
| Phase 3: US1 (Vault Setup) | T010–T013 | US1 | — |
| Phase 4: US2 (Sentinel) | T014–T018 | US2 | Phase 3+4 parallelizable |
| Phase 5: US3 (Loop) | T019–T023 | US3 | — |
| Phase 6: Integration Test | T024–T033 | — | Sequential manual test |
| Phase 7: Polish | T034–T039 | — | T034–T036, T039 parallelizable |

**Total tasks**: 39
**Tasks per user story**: US1=4, US2=5, US3=5
**Parallel opportunities**: 4 (Phase 1 tail), 1 (Phase 3+4 concurrent), 4 (Phase 7)
**Suggested MVP scope**: Phases 1–3 (T001–T013) — vault initialization proof-of-concept
**Format validation**: All 39 tasks follow `- [ ] T### [P?] [US?] Description with file path` format ✅
