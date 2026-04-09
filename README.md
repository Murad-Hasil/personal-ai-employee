# Personal AI Employee — Digital FTE

> A production-ready, local-first AI employee that handles email triage, invoice processing, social media drafting, and CEO briefings — autonomously, with Human-in-the-Loop approval gates.

## What This Is

**Personal AI Employee** is a four-tier autonomous agent system that acts as a Digital Full-Time Employee (FTE). It monitors an Obsidian vault for incoming tasks, reasons over them using LLMs, and executes actions — drafting invoices in Odoo, triaging emails, preparing social posts — all while requiring human approval before any irreversible action.

---

## 4-Tier Architecture

```
┌─────────────────────────────────────────────────────────┐
│  TIER 4: PLATINUM  — Cloud Executive + Multi-Model Brain │
│  Groq (cloud) + Claude (local) · Distributed · Always-on │
├─────────────────────────────────────────────────────────┤
│  TIER 3: GOLD      — Autonomous Business Operations      │
│  Odoo · Social Media · CEO Briefing · Financial BI       │
├─────────────────────────────────────────────────────────┤
│  TIER 2: SILVER    — Intelligent Assistant               │
│  Gmail Watcher · Email Triage · HITL Approvals           │
├─────────────────────────────────────────────────────────┤
│  TIER 1: BRONZE    — Foundation & Vault                  │
│  Obsidian Vault · File Watcher · Markdown Action Files   │
└─────────────────────────────────────────────────────────┘
```

| Phase | Tier | Status | Key Capability |
|-------|------|--------|----------------|
| 1 | Bronze | ✅ Complete | Vault structure, file-watching loop |
| 2 | Silver | ✅ Complete | Gmail triage, HITL approval workflow |
| 3 | Gold | ✅ Complete | Odoo invoicing, social media, CEO briefing |
| 4 | Platinum | ✅ Complete | Multi-model brain, cloud/local split, PM2 |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM (cloud) | Groq (`llama-3.1-8b-instant`) |
| LLM (local) | Anthropic Claude (`claude-sonnet-4-6`) |
| LLM (alt) | OpenRouter (any model via API) |
| State / Vault | Obsidian (local Markdown + YAML front-matter) |
| ERP | Odoo Community Edition (XML-RPC) |
| Browser Automation | Playwright (social media posting) |
| Runtime | Python 3.12 + `uv` package manager |
| Process Management | PM2 (cloud VM) |
| Email | Gmail API (MCP server) |

---

## Core Philosophies

### Local-First
All state lives in a local Obsidian vault as plain Markdown files with YAML front-matter. No external database, no cloud dependency for state. The vault is the source of truth.

```
AI_Employee_Vault/
├── Needs_Action/     ← incoming tasks (drop files here)
├── In_Progress/      ← claimed by agent (atomic rename)
├── Pending_Approval/ ← awaiting human HITL approval
├── Done/             ← completed tasks
├── Plans/            ← drafted content (social posts, etc.)
└── Logs/             ← errors and audit trail
```

### Human-in-the-Loop (HITL)
Every irreversible action requires explicit human approval. The agent proposes; the human decides. No email is sent, no invoice confirmed, no social post published without a human reviewing the file in `Pending_Approval/` first.

### Atomic Claim Protocol
Tasks are claimed via `os.rename()` — an atomic filesystem operation. This prevents two agents from processing the same task simultaneously, enabling safe multi-agent coordination without a message broker.

---

## Quick Start

```bash
# Clone and navigate
git clone <repo-url>
cd personal-ai-employee

# Choose your phase (start with Platinum for full capability)
cd phase-4-platinum
cp .env.example .env
# Fill in GROQ_API_KEY and VAULT_PATH

uv sync
uv run python -m orchestrator.watchdog_loop
```

Drop a `.md` file into `AI_Employee_Vault/Needs_Action/` with:
```yaml
---
task_type: email_triage
domain: local
---
Email content here...
```

Within 60 seconds, find the AI's response in `Pending_Approval/`.

---

## Project Structure

```
personal-ai-employee/
├── phase-1-bronze/      # Foundation & Vault watcher
├── phase-2-silver/      # Gmail & HITL assistant
├── phase-3-gold/        # Odoo, social, CEO briefing
├── phase-4-platinum/    # Multi-model, distributed
├── AI_Employee_Vault/   # Obsidian vault (local state)
├── specs/               # SDD specs, plans, tasks
├── history/             # Prompt History Records (PHRs)
└── tools/               # MCP servers (Gmail, etc.)
```

---

## Security

- All secrets in `.env` files — never committed
- `credentials.json`, `gcp-oauth.keys.json`, `gmail-token.json` — gitignored
- Browser session directories — gitignored
- Cloud agent has ONLY Groq credentials (zero access to Odoo/WhatsApp)
- Human approval required before any side-effect
- **Log Retention**: System logs in `AI_Employee_Vault/Logs/` must be retained for a minimum of **90 days** for auditing purposes. Do not delete log files within this window.

---

## License

Private — All Rights Reserved.
