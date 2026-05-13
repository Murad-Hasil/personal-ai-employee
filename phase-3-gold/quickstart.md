# Phase 3 Gold — Quickstart Guide

## Prerequisites

- Python 3.12 (managed via `uv`)
- Odoo Community Edition running locally (accessible via XML-RPC)
- Obsidian vault initialized at your chosen path

## Setup Steps

### 1. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your Odoo connection details and vault path.

### 2. Install dependencies

```bash
cd phase-3-gold/
uv sync
```

### 3. Verify vault structure

The orchestrator will create missing directories automatically on startup. Confirm your vault path is correct in `.env`.

### 4. Start the orchestrator

```bash
uv run python -m orchestrator.watchdog_loop
```

Expected output:
```
[STARTUP] Validating environment...
[STARTUP] Vault directories verified
[STARTUP] Odoo connection verified
[STARTUP] InvoiceRequestWatcher active on /Needs_Action/
=== All watchers initialized - entering monitoring loop ===
```

### 5. Test invoice detection (US1)

Drop a markdown file into your vault's `/Needs_Action/` folder:

```markdown
Please invoice Ali Khan for $1,500 USD for web development services, due March 15th
```

Within 30 seconds you should see:
- A draft invoice in Odoo
- A file in `/Pending_Approval/INVOICE_REQUEST_*.md` with the Odoo link
- A new row in `/Accounting/Bank_Transactions.md`

### 6. Test financial health dashboard (Phase 7)

```bash
uv run python -c "
from pathlib import Path
import os
from dotenv import load_dotenv
load_dotenv()
from bi.fetch_financial_health import fetch_financial_health
fetch_financial_health(Path(os.environ['VAULT_PATH']))
"
```

Check your vault's `Dashboard.md` for the updated financial summary.

## Troubleshooting

**Startup error — missing env vars**: Check `.env` contains all required keys from `.env.example`.

**Odoo auth failed**: Verify `ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_PASSWORD` are correct.

**Invoice not detected**: Confirm the file is a `.md` file and contains the word "invoice" or "bill".

**Log file location**: `phase-3-gold/orchestrator/odoo-integration.log`
