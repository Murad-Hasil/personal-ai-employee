# Phase 3 — Gold: Autonomous Business Operations

> The autonomous layer. The AI employee handles real business workflows: drafting Odoo invoices from natural language, managing social media (LinkedIn, Instagram, X), generating weekly CEO briefings, and maintaining a financial health dashboard.

## What This Phase Does

- **Invoice Processing** — detects invoice requests in natural language, extracts details with Claude, creates draft invoices in Odoo via XML-RPC, awaits HITL approval before confirming
- **Social Media Automation** — drafts and publishes posts to LinkedIn, Instagram, X/Twitter via Playwright browser automation
- **CEO Briefing** — generates a weekly "Monday Morning CEO Briefing" from vault data and Odoo financial stats
- **Financial BI Dashboard** — fetches Odoo data and updates `Dashboard.md` with revenue, outstanding invoices, and cash flow

## Workflow: Invoice

```
Needs_Action/invoice_request.md  (natural language)
       ↓
Claude extracts: vendor, amount, due date, currency
       ↓
Odoo XML-RPC: account.move draft created
       ↓
Pending_Approval/INVOICE_REQUEST_*.md  ← Human reviews + Odoo link
       ↓
Human approves → action_post() confirms invoice in Odoo
```

## Workflow: Social Media

```
Needs_Action/social_post_request.md
       ↓
Claude drafts post text + hashtags
       ↓
Plans/social_post_draft.md  ← Human reviews
       ↓
Human moves to Approved/ → Playwright publishes to platform
```

## Setup

```bash
cd phase-3-gold/
cp .env.example .env
# Fill in: ODOO_URL, ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, VAULT_PATH, ANTHROPIC_API_KEY
uv sync
uv run python -m orchestrator.watchdog_loop
```

See [quickstart.md](quickstart.md) for detailed setup and testing steps.

## Key Files

| File/Dir | Purpose |
|----------|---------|
| `orchestrator/watchdog_loop.py` | Main orchestration loop |
| `orchestrator/odoo_client.py` | Odoo XML-RPC wrapper |
| `skills/extract_invoice_details.py` | Claude-powered NLP extraction |
| `skills/create_draft_invoice.py` | Odoo invoice creation |
| `skills/generate_approval_request.py` | HITL approval file writer |
| `watchers/invoice_request_watcher.py` | Detects invoice files |
| `bi/fetch_financial_health.py` | CEO Dashboard updater |
| `utils/bank_transactions_helper.py` | Bank reconciliation logic |

## Supported Task Types

| `task_type` | Description |
|-------------|-------------|
| `invoice_request` | Natural language → Odoo draft invoice |
| `social_draft` | Request → drafted social post |
| `social_post_execute` | Approved draft → Playwright publish |
| `financial_health` | Trigger → update Dashboard.md |

## Security Notes

- Odoo credentials stay in `.env` — never committed
- Social session cookies stored in `*-session/` directories — gitignored
- All actions go through `Pending_Approval/` before execution

## Dependencies

- `anthropic` — Claude SDK
- `python-frontmatter` — YAML front-matter
- `playwright` — browser automation for social media
- `watchdog` — filesystem monitoring
- `python-dotenv` — env loading
- `python-dateutil` — date parsing
- Python 3.12 via `uv`
