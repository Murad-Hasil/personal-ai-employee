# Phase 2 — Silver: Intelligent Assistant

> The assistant layer. Integrates Gmail via the MCP server, watches for incoming emails, triages them with Claude, and surfaces draft replies for human approval — full Human-in-the-Loop workflow.

## What This Phase Does

- **Gmail Watcher** — polls Gmail API for unread messages and converts them to Markdown action files
- **Email Triage** — uses Claude to classify urgency (urgent / routine / ignore) and draft replies
- **HITL Approval** — writes draft replies to `Pending_Approval/` for human review before sending
- **Approval Watcher** — detects when humans approve files and triggers execution (e.g. send reply)

## Workflow

```
Gmail (new email)
       ↓
GmailWatcher → Needs_Action/email-*.md
       ↓
Orchestrator picks up file
       ↓
Claude triages + drafts reply
       ↓
Pending_Approval/email-*.md  ← Human reviews here
       ↓
Human moves to Approved/ → ApprovalWatcher sends reply
```

## Setup

```bash
cd phase-2-silver/
cp ../.env.example .env
# Set ANTHROPIC_API_KEY and Gmail credentials path
uv sync
uv run python main.py
```

### Gmail API Setup

1. Create a Google Cloud project with Gmail API enabled
2. Download `credentials.json` (OAuth 2.0 desktop app)
3. On first run, browser opens for OAuth consent — token saved to `gmail-token.json`

> **Security**: Both `credentials.json` and `gmail-token.json` are gitignored. Never commit these files.

## Key Files

| File | Purpose |
|------|---------|
| `gmail_watcher.py` | Polls Gmail, creates action files |
| `approval_watcher.py` | Watches `Approved/`, triggers send |
| `orchestrator/` | Core loop + skill dispatch |
| `sentinels/` | File event handlers |

## HITL Philosophy

This phase establishes the **Human-in-the-Loop** contract used by all higher tiers:

1. Agent **proposes** an action by writing to `Pending_Approval/`
2. Human **reviews** the file in Obsidian
3. Human **approves** by moving to `Approved/` (or deletes to reject)
4. Agent **executes** only after human approval

No email is ever sent without explicit human consent.

## Dependencies

- `anthropic` — Claude SDK for triage reasoning
- `google-api-python-client` — Gmail API
- `watchdog` — filesystem monitoring
- `python-frontmatter` — YAML front-matter
- Python 3.12 via `uv`
