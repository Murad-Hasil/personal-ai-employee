# Phase 1 — Bronze: Foundation & Vault

> The foundation layer. Establishes the Obsidian vault structure and a Python file-watching loop that detects new task files and routes them to the right handler.

## What This Phase Does

- Defines the **Obsidian vault directory schema** used by all higher tiers
- Runs a **filesystem watcher** (via `watchdog`) on `Needs_Action/`
- Parses **YAML front-matter** from Markdown action files
- Routes tasks to registered skill handlers
- Provides the **base orchestrator loop** that all later phases extend

## Vault Structure

```
AI_Employee_Vault/
├── Needs_Action/       ← Drop new task files here
├── In_Progress/        ← Agent moves files here while working
├── Pending_Approval/   ← Agent output awaiting human review
├── Done/               ← Completed and approved tasks
├── Plans/              ← Drafted plans (not yet approved)
├── Approved/           ← Human-approved plans ready to execute
└── Logs/               ← Error logs and audit trail
```

## Action File Format

Every task is a Markdown file with YAML front-matter:

```markdown
---
task_type: email_triage
domain: local
source: gmail
created_at: 2026-03-12T00:00:00Z
---

Body text describing the task...
```

The `task_type` field determines which skill handles the file.

## Setup

```bash
cd phase-1-bronze/
cp ../.env.example .env   # or create your own .env
uv sync
uv run python main.py
```

## Key Files

| File | Purpose |
|------|---------|
| `main.py` | Entry point — starts the watchdog loop |
| `orchestrator/` | Core loop, task routing, skill registry |
| `sentinels/` | Filesystem event handlers |
| `filesystem_watcher.py` | Watchdog integration |

## Dependencies

- `watchdog` — filesystem event monitoring
- `python-frontmatter` — YAML front-matter parsing
- `python-dotenv` — `.env` loading
- Python 3.12 via `uv`
