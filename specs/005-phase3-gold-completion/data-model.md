# Data Model: Phase 3 Gold Tier Final Completion

**Generated**: 2026-02-28 | **Feature**: 005-phase3-gold-completion

---

## Core Entities

### 1. InvoiceRequest

A natural-language message dropped into `/Needs_Action/` triggering the invoice workflow.

| Field | Type | Source | Notes |
|-------|------|---------|-------|
| `file_path` | Path | filesystem | Full path to the `.md` file |
| `raw_content` | str | file read | Full file text |
| `sender_info` | dict | YAML front-matter | `{name, email, phone, channel}` — optional |
| `detected_at` | datetime | watcher event | Timestamp of `on_created` event |

**State transitions**: `on_created` → `processing` → `done` (moved to `/Done/`) or `error` (preserved in `/Needs_Action/`, error file created)

---

### 2. ExtractedInvoiceDetails

The structured output of `extract_invoice_details()`.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `client_name` | str \| None | No | None triggers `[NEEDS REVIEW: missing client name]` |
| `amount` | float \| None | Yes | None triggers `[NEEDS REVIEW: missing amount]` |
| `currency` | str | No | Default: `"USD"` |
| `description` | str | No | Default: `"Consulting Services"` |
| `due_date` | str \| None | No | ISO format `YYYY-MM-DD`; None → 30 days from today |
| `extraction_confidence` | str | Yes | `"high"` or `"low"` |
| `needs_review` | list[str] | Yes | Empty list if high confidence |

**Confidence rules**:
- `"high"` = amount present AND at least one of (client_name, description) present
- `"low"` = amount missing OR all optional fields missing

---

### 3. OdooInvoiceDraft

The result returned by `create_draft_invoice()` after calling OdooClient.

| Field | Type | Notes |
|-------|------|-------|
| `success` | bool | False if Odoo call failed |
| `odoo_invoice_id` | int \| None | Odoo record ID (account.move) |
| `odoo_invoice_url` | str \| None | `{ODOO_URL}/web#id={id}&model=account.move` |
| `invoice_number` | str \| None | e.g. `"INV/2026/00001"` |
| `amount_total` | float \| None | Confirmed amount from Odoo response |
| `state` | str | `"draft"` |
| `partner_id` | int \| None | Odoo partner ID; None if unmatched |
| `partner_name` | str \| None | Matched partner name from Odoo |
| `error_message` | str \| None | Human-readable error if success=False |

---

### 4. ApprovalRequestFile

The YAML-front-matter markdown file written to `/Pending_Approval/`.

**Filename pattern**: `INVOICE_REQUEST_{timestamp}_{client_slug}.md`

**YAML front-matter schema**:
```yaml
type: invoice_approval
odoo_invoice_id: <int>
odoo_invoice_url: <str>
client_name: <str>          # or "Unknown"
amount: <float>
currency: <str>             # "USD"
description: <str>
due_date: <str>             # YYYY-MM-DD
source_channel: <str>       # "needs_action_file"
request_date: <str>         # ISO datetime
approval_status: pending
needs_review:               # empty list or list of strings
  - "[NEEDS REVIEW: missing client name]"
```

---

### 5. BankTransactionEntry

A new row added to `Bank_Transactions.md` upon draft creation.

**Markdown table columns**: `| Transaction ID | Date | Amount | Category | Description | Synced to Odoo | Odoo Entry ID | Sync Error |`

| Column | Value for draft invoice |
|--------|------------------------|
| `Transaction ID` | `INV-{odoo_invoice_id}` |
| `Date` | Today ISO |
| `Amount` | Extracted amount |
| `Category` | `revenue` |
| `Description` | Extracted description |
| `Synced to Odoo` | `true` |
| `Odoo Entry ID` | `{odoo_invoice_id}` |
| `Sync Error` | (empty) |

---

### 6. FinancialHealthSnapshot

The aggregated data written into `Dashboard.md` by `fetch_financial_health.py`.

| Field | Type | Odoo Source |
|-------|------|-------------|
| `total_unpaid` | float | SUM of `amount_residual` |
| `open_invoices` | int | COUNT of matching records |
| `overdue_clients` | list[dict] | `invoice_date_due < today`, sorted asc by date |
| `last_updated` | str | ISO datetime of execution |

**Dashboard section markers** (never removed):
```markdown
<!-- FINANCIAL_HEALTH_START -->
...updated content...
<!-- FINANCIAL_HEALTH_END -->
```

---

### 7. StartupError

Written to `/Needs_Action/STARTUP_ERROR_{timestamp}.md` when startup validation fails.

| Field | Content |
|-------|---------|
| `type` | `startup_error` |
| `error_type` | `missing_env` \| `odoo_auth_failed` \| `vault_missing` |
| `missing_vars` | list of missing env var names (if applicable) |
| `remediation` | Human-readable checklist of fix steps |
| `timestamp` | ISO datetime |

---

## State Machines

### Invoice Request Processing

```
[NEW FILE in /Needs_Action/]
        ↓
[is_invoice_request() → False] → SKIP (file left in place, no log)
        ↓ True
[extract_invoice_details()]
        ↓
[confidence=low?] → add [NEEDS REVIEW] flags to approval request
        ↓
[create_draft_invoice()]
        ↓
[Odoo unreachable?] → write ODOO_OFFLINE_{ts}.md → PRESERVE original → CONTINUE monitoring
        ↓ Success
[add_transaction_row() with file lock]
        ↓
[generate_approval_request() → /Pending_Approval/]
        ↓
[move source file → /Done/]
```

### Startup Validation

```
[watchdog_loop.py starts]
        ↓
[validate_startup()]
  ├── check env vars → FAIL → write STARTUP_ERROR.md → sys.exit(1)
  ├── validate_vault_directories() → FAIL → write STARTUP_ERROR.md → sys.exit(1)
  └── health_check_odoo_connection() → FAIL → write STARTUP_ERROR.md → sys.exit(1)
        ↓ All pass
[start InvoiceRequestWatcher on /Needs_Action/]
[start ApprovalListener on /Approved/]
[enter main monitoring loop]
```

---

## File Interfaces (Contracts)

### extract_invoice_details(message_content, sender_info) → dict

```
Input:
  message_content: str  (full file text)
  sender_info: dict     ({name, email, phone} — may be empty)

Output: {
  client_name: str | None,
  amount: float | None,
  currency: str,          # default "USD"
  description: str,
  due_date: str | None,   # YYYY-MM-DD
  extraction_confidence: "high" | "low",
  needs_review: list[str]
}
```

### fetch_financial_health(odoo_client, vault_path) → bool

```
Input:
  odoo_client: OdooClient  (authenticated)
  vault_path: Path

Output: bool  (True = success, False = Odoo error)

Side effects:
  SUCCESS → updates <!-- FINANCIAL_HEALTH_START/END --> section in Dashboard.md
  FAILURE → appends error to Logs/financial-health.log
           → creates /Needs_Action/ODOO_OFFLINE_HEALTH_{ts}.md
           → Dashboard.md UNCHANGED
```

### add_transaction_row(transaction_id, date, amount, category, description, vault_path) → None

```
Input: (as currently defined)
Locking: fcntl.LOCK_EX on Bank_Transactions.md, 10s timeout
Error: raises TimeoutError if lock not acquired within 10s
```
