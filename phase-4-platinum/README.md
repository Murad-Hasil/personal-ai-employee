# Phase 4 — Platinum: Cloud Executive + Multi-Model Brain

> The distributed cloud layer. Two agents run simultaneously — a lightweight cloud agent (Groq) handles high-frequency triage 24/7, while the local agent (Claude) handles sensitive execution. Coordinated via atomic file claims on a shared Obsidian vault.

## What This Phase Does

- **Multi-Model Brain** — switch LLM providers (`anthropic` / `groq` / `openrouter`) via a single `LLM_PROVIDER` env var, no code changes
- **Cloud + Local split** — cloud agent has ONLY Groq credentials; local agent has Odoo, WhatsApp, Claude access
- **Atomic claim protocol** — `os.rename()` prevents double-processing across agents
- **Heartbeat TTL** — stale tasks auto-reclaimed after `CLAIM_TTL_MINUTES`
- **PM2 process management** — always-on on Ubuntu VM with auto-restart
- **Startup validator** — 3-stage check before loop starts (env vars, LLM provider, vault path)

## Architecture

```
┌──────────────────────────┐     ┌──────────────────────────┐
│    CLOUD AGENT (VM)      │     │    LOCAL AGENT (PC)       │
│  LLM_PROVIDER=groq       │     │  LLM_PROVIDER=anthropic   │
│  domain=cloud            │     │  domain=local             │
│  Skills:                 │     │  Skills:                  │
│  • triage_email          │     │  • finalize_invoice       │
│  • draft_social_post     │     │  • execute_social_post    │
└────────────┬─────────────┘     └────────────┬──────────────┘
             │                                │
             └────────────┬───────────────────┘
                          │
              ┌───────────▼────────────┐
              │   AI_Employee_Vault/   │
              │   (shared filesystem   │
              │    or git-synced)      │
              └────────────────────────┘
```

## Domain Routing

Every action file has a `domain:` field in YAML front-matter:

```yaml
---
task_type: email_triage
domain: cloud        ← picked up by cloud agent
---
```

```yaml
---
task_type: financial_finalization
domain: local        ← picked up by local agent
---
```

## Setup — Local Agent

```bash
cd phase-4-platinum/
cp .env.example .env
# Set: LLM_PROVIDER=groq, GROQ_API_KEY, VAULT_PATH, AGENT_ID=local, AGENT_DOMAIN=local
uv sync
uv run python -m orchestrator.watchdog_loop
```

## Setup — Cloud Agent (Ubuntu VM)

```bash
# On the VM
bash setup_vm.sh              # installs uv, PM2, Node.js
cp .env.cloud.example .env    # set GROQ_API_KEY, VAULT_PATH
pm2 start ecosystem.cloud.config.js
pm2 save
```

## Key Files

| File | Purpose |
|------|---------|
| `orchestrator/brain.py` | LLM provider router (`LLM_PROVIDER` toggle) |
| `orchestrator/providers/` | AnthropicProvider, GroqProvider, OpenRouterProvider |
| `orchestrator/claim_manager.py` | Atomic `os.rename()` claim + heartbeat + TTL |
| `orchestrator/domain_manager.py` | `domain:` field routing + skill dispatch |
| `orchestrator/watchdog_loop.py` | Main orchestration loop |
| `orchestrator/startup_validator.py` | 3-stage startup check |
| `skills/triage_email.py` | Cloud skill → Pending_Approval/ |
| `skills/draft_social_post.py` | Cloud skill → Plans/ |
| `skills/finalize_invoice.py` | Local skill → Odoo XML-RPC confirm |
| `skills/execute_social_post.py` | Local skill → MCP social post |
| `sync/vault_sync.sh` | Git add/commit/pull-rebase/push for vault |
| `ecosystem.cloud.config.js` | PM2 cloud config (watchdog + vault-sync cron) |
| `ecosystem.local.config.js` | PM2 local config |
| `setup_vm.sh` | Idempotent Ubuntu 22.04 VM bootstrap |

## Environment Variables

| Variable | Cloud | Local | Description |
|----------|-------|-------|-------------|
| `LLM_PROVIDER` | `groq` | `anthropic` | Active LLM backend |
| `GROQ_API_KEY` | ✅ | optional | Groq API key |
| `ANTHROPIC_API_KEY` | ❌ never | ✅ | Claude API key |
| `AGENT_ID` | `cloud` | `local` | Unique agent identifier |
| `AGENT_DOMAIN` | `cloud` | `local` | Which domain to claim |
| `VAULT_PATH` | VM path | local path | Path to AI_Employee_Vault |
| `CLAIM_TTL_MINUTES` | `30` | `30` | Stale task reclaim timeout |

## Tests

```bash
cd phase-4-platinum/
uv run pytest tests/ -v
# 13/13 tests passing
```

## Supported Task Types

| `task_type` | Domain | Skill |
|-------------|--------|-------|
| `email_triage` | cloud | Groq triage → Pending_Approval/ |
| `social_draft` | cloud | Groq draft → Plans/ |
| `financial_finalization` | local | Odoo invoice confirm |
| `social_post_execute` | local | Playwright publish |
