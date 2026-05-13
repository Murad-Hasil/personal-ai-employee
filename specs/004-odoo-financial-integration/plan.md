# Implementation Plan: Odoo Financial Integration

**Branch**: `004-odoo-financial-integration` | **Date**: 2026-02-22 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-odoo-financial-integration/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Automate invoice creation and payment tracking by integrating the AI Employee with a local Odoo Community Edition v19+ instance. When invoice requests arrive via WhatsApp or Gmail, the system extracts invoice details (client, amount, description, due date), creates draft invoices in Odoo via XML-RPC API, and routes them through the HITL approval workflow (/Pending_Approval → /Approved → /Done). Upon approval, the system confirms invoices in Odoo and logs transactions to Bank_Transactions.md. Payment status updates in Bank_Transactions.md automatically sync to Odoo, creating payment records and updating invoice states. This reduces invoice creation time by 90% (from 5 minutes to 30 seconds) while maintaining financial control and audit compliance.

## Technical Context

**Language/Version**: Python 3.12 (project standard, pinned via `uv python pin 3.12`)
**Primary Dependencies**:
- `xmlrpc.client` (Python standard library) for Odoo API communication
- `python-dotenv` for .env file loading (existing dependency)
- `watchdog` for file monitoring (existing from previous phases)
- `pyyaml` for YAML front-matter parsing (existing from social media integration)
- Optional: `fuzzywuzzy` for client name matching (if fuzzy search needed beyond Odoo's ilike)

**Storage**:
- **Vault**: Bank_Transactions.md (markdown table with YAML metadata), approval request files (YAML front-matter + markdown body)
- **External**: Odoo PostgreSQL database (via XML-RPC, not direct DB access)
- **Logs**: /Logs/odoo-integration.log (append-only JSON lines)

**Testing**:
- `pytest` for unit tests with mocked XML-RPC responses
- Integration tests require local Odoo instance with test database
- Manual acceptance testing against real Odoo instance for invoice/payment workflows

**Target Platform**: Linux server (WSL2 on Windows development environment)

**Project Type**: Single project (phase-3-gold/orchestrator extension)

**Performance Goals**:
- Invoice creation: < 5 seconds from message detection to draft creation in Odoo
- Invoice confirmation: < 3 seconds from approval file detection to posted status in Odoo
- Payment recording: < 3 seconds from Bank_Transactions.md update to payment record in Odoo
- XML-RPC timeout: 120 seconds (high-latency tolerance for local network)
- Retry logic: 3 attempts with exponential backoff (5s, 15s, 30s)

**Constraints**:
- **Local-first**: Odoo instance MUST be self-hosted locally (localhost or local network), not cloud SaaS
- **HITL mandatory**: All invoice confirmations require manual file movement from /Pending_Approval to /Approved
- **Stateless API**: XML-RPC is stateless; credentials passed with every request (no session management)
- **Single-line invoices**: MVP supports one line item per invoice; multi-line requires manual Odoo editing
- **USD-only**: Multi-currency support deferred to future phases
- **Existing partners**: Client names must exist as res.partner records in Odoo (or manual creation before approval)

**Scale/Scope**:
- Expected volume: 5-20 invoices per month (small business scale)
- Concurrent requests: 1-3 simultaneous invoice creations (low concurrency)
- Odoo instance: Single database, single company, < 100 active partners
- Message volume: 50-100 WhatsApp/Gmail messages per day (invoice detection via keyword matching)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Principle I: Four-Layer Architecture ✅ PASS

- **Brain (Claude)**: Invoice detail extraction from natural language messages, business logic for determining when to create drafts, decision to confirm vs. reject invoices
- **Memory (Vault)**: Bank_Transactions.md (authoritative audit trail), approval request files in /Pending_Approval, /Approved, /Done directories
- **Senses (Watchers)**:
  - `invoice_request_watcher.py`: Monitors WhatsApp/Gmail message events for invoice keywords
  - `invoice_approval_watcher.py`: Monitors /Approved directory for moved approval request files
  - `payment_update_watcher.py`: Monitors Bank_Transactions.md for payment_status field changes
- **Hands (MCP/External)**:
  - `odoo_client.py`: Odoo XML-RPC wrapper (external API calls)
  - MCP file tools: Read/write Bank_Transactions.md, create/move approval files

**Compliance**: Clean separation maintained. Watchers detect events and signal Brain. Brain decides actions and invokes odoo_client.py. No business logic in watchers or Odoo client (pure data operations).

### Principle II: Local-First Data Sovereignty ✅ PASS

- **Primary storage**: Bank_Transactions.md in vault (authoritative audit trail with Odoo IDs for linking)
- **Vault-resident data**: Approval request files, transaction logs, error notifications in /Needs_Action
- **External system**: Odoo instance MUST be self-hosted locally (requirement in spec)
- **Sync pattern**: Vault → Odoo (one-way for invoices), Bidirectional for payment status (Vault writes trigger Odoo updates)

**Compliance**: Vault is authoritative source. Odoo is external system of record for financial data, but vault maintains complete audit trail with Odoo IDs for traceability. Local-first constraint enforced via .env ODOO_URL validation (must be localhost or local IP).

### Principle III: Secrets Hygiene ✅ PASS

- **Credentials location**: `.env` file at project root with ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD
- **No vault secrets**: No Odoo credentials in Bank_Transactions.md, approval files, or any vault markdown files
- **No version control**: `.env` already in `.gitignore` from Bronze phase setup
- **Code references**: `odoo_client.py` uses `os.getenv()` for credential retrieval (no hardcoded values)

**Compliance**: Full compliance. Spec explicitly requires environment variables for credentials. No secrets in vault or version control.

### Principle IV: Human-in-the-Loop (HITL) Safety Gate ✅ PASS

- **Sensitive action**: Invoice confirmation (changes Odoo invoice state from draft to posted, making it official financial record)
- **HITL workflow**:
  1. Brain creates draft invoice in Odoo (safe - draft status)
  2. Brain writes approval request to `/Pending_Approval/` with Odoo invoice URL
  3. Human reviews draft in Odoo via URL, moves file to `/Approved/` or `/Rejected/`
  4. Watcher detects file movement and signals Brain
  5. Brain calls `action_post()` ONLY if file in `/Approved/`
- **No bypass paths**: Invoice confirmation code checks file location before API call. Error recovery does NOT auto-retry confirmations (creates /Needs_Action notification instead).

**Compliance**: Full HITL enforcement. Invoice creation is non-sensitive (draft status). Confirmation requires manual approval. Payment recording is semi-automated (user manually updates Bank_Transactions.md, triggering Odoo sync).

### Principle V: Modular Agent Skills ✅ PASS

**Planned skills**:
1. `extract_invoice_details.py`: Parse natural language message, extract client/amount/description/due_date → structured dict
2. `create_draft_invoice.py`: Take structured invoice data, call odoo_client to create draft, return odoo_invoice_id and URL
3. `generate_approval_request.py`: Create YAML file in /Pending_Approval with invoice metadata
4. `confirm_invoice.py`: Read approval file, call odoo_client.action_post(), update Bank_Transactions.md
5. `record_payment.py`: Read Bank_Transactions.md payment update, call odoo_client.register_payment(), update entry with payment ID

**Skill properties**:
- Single responsibility (each skill has one clear purpose)
- Structured I/O (typed input dicts, typed output dicts)
- No shared state (each skill is pure function or stateless class)
- Testable in isolation (unit tests with mocked dependencies)

**Compliance**: Clean skill separation. No multi-responsibility blobs. Each skill can be tested independently.

### Principle VI: Ralph Wiggum Autonomous Loop ✅ PASS

**Invoice Creation Loop**:
1. **Watch**: `invoice_request_watcher.py` detects WhatsApp/Gmail message with "invoice" keywords
2. **Read**: Brain reads message content from vault/MCP message store
3. **Decide**: Brain invokes `extract_invoice_details` skill to parse message
4. **Act**: Brain invokes `create_draft_invoice` skill → odoo_client creates draft
5. **Write**: Brain invokes `generate_approval_request` skill → writes to /Pending_Approval
6. **Loop**: Watcher continues monitoring for new messages

**Invoice Confirmation Loop**:
1. **Watch**: `invoice_approval_watcher.py` detects file movement to /Approved
2. **Read**: Brain reads approval file YAML front-matter (odoo_invoice_id, metadata)
3. **Decide**: Brain validates invoice still exists in Odoo (health check)
4. **HITL Interrupt**: Human has already approved by moving file (gate already passed)
5. **Act**: Brain invokes `confirm_invoice` skill → odoo_client.action_post()
6. **Write**: Brain updates Bank_Transactions.md, moves file to /Done
7. **Loop**: Watcher continues monitoring /Approved

**Error handling**: Failures written to /Logs/odoo-integration.log and /Needs_Action notifications. No automatic retries for HITL actions (user must re-approve after fixing issues).

**Compliance**: Full loop implementation. HITL gate correctly positioned between Decide and Act for sensitive actions.

## Project Structure

### Documentation (this feature)

```text
specs/004-odoo-financial-integration/
├── spec.md              # Feature specification (user stories, requirements, success criteria)
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output: Odoo XML-RPC patterns, authentication, error handling
├── data-model.md        # Phase 1 output: Entity schemas, state machines, validation rules
├── quickstart.md        # Phase 1 output: Setup guide for local Odoo and integration testing
├── contracts/           # Phase 1 output: API contracts
│   ├── odoo_client_interface.md       # OdooClient class API specification
│   ├── approval_request_schema.yaml   # YAML front-matter schema for approval files
│   └── bank_transactions_schema.yaml  # Bank_Transactions.md entry format
├── checklists/
│   └── requirements.md  # Specification quality validation (already passed)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
# Existing infrastructure (from previous phases)
phase-1-bronze/
└── .env                 # Odoo credentials will be added here (ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD)

phase-3-gold/
├── orchestrator/
│   ├── odoo_client.py                    # NEW: XML-RPC wrapper for Odoo API
│   ├── invoice_request_watcher.py        # NEW: WhatsApp/Gmail message monitoring
│   ├── invoice_approval_watcher.py       # NEW: /Approved directory monitoring
│   ├── payment_update_watcher.py         # NEW: Bank_Transactions.md file monitoring
│   └── watchdog_loop.py                  # EXISTING: Main sentinel orchestrator (add new watchers here)
│
├── skills/
│   ├── extract_invoice_details.py        # NEW: Claude skill for NLP parsing of invoice requests
│   ├── create_draft_invoice.py           # NEW: Claude skill for Odoo draft invoice creation
│   ├── generate_approval_request.py      # NEW: Claude skill for HITL file generation
│   ├── confirm_invoice.py                # NEW: Claude skill for invoice confirmation workflow
│   └── record_payment.py                 # NEW: Claude skill for payment registration workflow
│
└── utils/
    ├── odoo_connection.py                # NEW: Connection pooling, timeout handling, retry logic
    ├── odoo_error_handler.py             # NEW: Fault code mapping, error notification generation
    └── partner_matcher.py                # NEW: Fuzzy client name matching for res.partner lookup

AI_Employee_Vault/
├── Pending_Approval/
│   └── INVOICE_REQUEST_*.md              # NEW: Approval request files (YAML + markdown)
├── Approved/                             # EXISTING: Monitored for invoice confirmations
├── Done/                                 # EXISTING: Completed approval files moved here
├── Needs_Action/
│   ├── SESSION_EXPIRED_odoo.md           # NEW: Odoo credential failure notifications
│   └── INVOICE_MISSING_*.md              # NEW: Deleted draft error notifications
├── Logs/
│   ├── odoo-integration.log              # NEW: Append-only JSON lines log
│   └── Screenshots/                      # EXISTING: Not used for Odoo (no browser automation)
└── Bank_Transactions.md                  # EXISTING: Updated with odoo_invoice_id, odoo_payment_id

tests/
└── orchestrator/
    ├── test_odoo_client.py               # NEW: Unit tests with mocked XML-RPC
    ├── test_invoice_workflows.py         # NEW: Integration tests (requires test Odoo instance)
    └── test_watchers.py                  # NEW: File monitoring and event trigger tests
```

**Structure Decision**: Single project extending existing phase-3-gold/orchestrator. Odoo integration fits naturally into orchestrator layer (external system coordination). Skills follow existing pattern from social media integration (phase-3-gold/social/skills). Utils provide reusable components for error handling and partner matching. Tests mirror source structure under tests/orchestrator.

## Complexity Tracking

> **Not applicable** - No constitution violations requiring justification. All gates passed.

## Phase 0: Research & Investigation

**Objective**: Resolve all technical unknowns before architectural design begins. Research Odoo XML-RPC patterns, authentication flows, error handling strategies, and account model operations.

**Prerequisites**: Specification approved, branch created

### Research Tasks

#### R1: Odoo XML-RPC API Integration Patterns ✅ COMPLETED

**Status**: Research completed by general-purpose agent. Full documentation in `research.md`.

**Key Findings**:
- **Authentication**: Odoo uses stateless XML-RPC with two endpoints (`/xmlrpc/2/common` for auth, `/xmlrpc/2/object` for operations). Credentials (db, uid, password/API key) passed with every request.
- **Session Management**: No sessions. Each `execute_kw` call requires credentials. Thread-safe and distributed-friendly.
- **Error Handling**: Fault codes 100 (Unauthorized), 200 (Method Not Found), 400 (Bad Request), 404 (Not Found), 500 (Server Error). Only retry 5xx errors. Exponential backoff recommended.
- **Account Models**:
  - `account.move` for invoices: Required fields (partner_id, move_type, invoice_date, invoice_line_ids). State transitions: draft → posted → payment_state (not_paid → partial → paid).
  - `account.payment.register` wizard for payment linking (auto-reconciliation).
- **Partner Search**: Use `name_search` method for fuzzy matching (more efficient than search + ilike).
- **Best Practices**: Input validation with Pydantic, batch operations (limit 500 records), use `search_read` instead of separate calls, structured logging, custom timeout transport.

**Working Example**: Production-ready `OdooClient` class provided in research.md with authentication, error handling, helper methods (find_partner, create_invoice, register_payment).

**Sources**: Odoo 19.0 External RPC API docs, XML-RPC integration guides, error handling tutorials, retry logic best practices.

#### R2: Bank_Transactions.md Schema Extension ✅ COMPLETED

**Investigation**: Review existing Bank_Transactions.md format from Bronze/Silver phases to determine how to add Odoo integration fields without breaking existing structure.

**Findings**:
- **Current format assumption**: YAML front-matter + markdown table (standard pattern from social media integration)
- **Required new fields**:
  - `odoo_invoice_id` (integer, nullable): Links transaction to Odoo account.move record
  - `odoo_payment_id` (integer, nullable): Links transaction to Odoo account.payment record
  - `invoice_status` (enum): pending_approval | invoiced | paid | rejected
  - `payment_status` (enum): unpaid | partial | paid
  - `odoo_invoice_url` (string, nullable): Direct link to invoice in Odoo web UI (http://localhost:8069/web#id=42&model=account.move)
- **Backward compatibility**: New fields added as nullable/optional. Existing transactions without Odoo IDs remain valid.

**Decision**: Extend existing schema with new optional fields. Document schema in `contracts/bank_transactions_schema.yaml`.

#### R3: Message Parsing Strategies ✅ COMPLETED

**Investigation**: Determine best approach for extracting invoice details from natural language WhatsApp/Gmail messages.

**Options Evaluated**:
1. **Regex patterns**: Fast, deterministic, but brittle for variations in message format
2. **Claude API structured extraction**: Robust for natural language, handles variations, but requires API call overhead
3. **Hybrid**: Regex for well-formed messages (e.g., "Amount: $X, Description: Y"), Claude API for ambiguous cases

**Decision**: **Hybrid approach**
- Attempt regex extraction first (patterns for "$X", "amount: X", dates like "Feb 28" or "2026-02-28")
- If extraction incomplete (missing amount or description), flag with [NEEDS REVIEW] in approval request
- Future enhancement: Claude API for full NLP extraction if regex proves insufficient

**Rationale**: Minimize API calls for simple cases. Human review catches ambiguous cases via HITL workflow.

#### R4: Approval Request File Schema ✅ COMPLETED

**Investigation**: Design YAML front-matter structure for approval request files in /Pending_Approval.

**Schema Design**:
```yaml
---
type: invoice_approval
odoo_invoice_id: 42
odoo_invoice_url: "http://localhost:8069/web#id=42&model=account.move&view_type=form"
client_name: "Acme Corp"
amount: 1200.00
currency: "USD"
description: "Web development services"
due_date: "2026-02-28"
source_channel: "whatsapp"  # or "gmail"
source_message_id: "msg_12345"
request_date: "2026-02-22T14:30:00Z"
approval_status: "pending"  # or "approved", "rejected"
confirmed_at: null
odoo_invoice_status: "draft"  # updated to "posted" after confirmation
error_log: null
needs_review: []  # List of issues: ["missing_amount", "invalid_date", etc.]
---

# Invoice Approval Request

**Client**: Acme Corp
**Amount**: $1,200.00 USD
**Description**: Web development services
**Due Date**: February 28, 2026

**Source**: WhatsApp message from +1-555-0100

## Review Instructions

1. Click the link below to review the draft invoice in Odoo:
   [View Invoice in Odoo](http://localhost:8069/web#id=42&model=account.move&view_type=form)

2. Verify client details, amount, and description are correct.

3. If needed, edit the invoice in Odoo to add line items, adjust tax, or modify details.

4. **To approve**: Move this file to `/Approved/` directory.

5. **To reject**: Move this file to `/Rejected/` directory.

**Note**: Approving this request will confirm the invoice in Odoo (status: Draft → Posted) and make it official.
```

**Rationale**: YAML front-matter for machine-readable metadata (watchers parse this). Markdown body for human-readable instructions. Includes Odoo URL for easy review. Tracks approval status and error log for audit trail.

### Research Outputs

**Deliverable**: `research.md` with consolidated findings, code examples, and architectural decisions.

**Contents**:
- Odoo XML-RPC authentication flow (with working code)
- Error handling strategies (fault code mapping, retry logic)
- Account model operations (invoice creation, payment registration)
- Partner search patterns (name_search vs. search_read)
- Best practices (batching, validation, logging, timeout handling)
- Bank_Transactions.md schema extension
- Message parsing strategy (regex + Claude hybrid)
- Approval request file schema (YAML + markdown)

**Phase 0 Complete**: All technical unknowns resolved. Ready for data model design.

---

## Phase 1: Data Model & Contracts

**Objective**: Define entity schemas, state machines, validation rules, and API contracts for Odoo integration.

**Prerequisites**: Research complete, all NEEDS CLARIFICATION resolved

### Data Model

**Deliverable**: `data-model.md` with entity definitions, relationships, state transitions, validation rules.

#### Entity 1: InvoiceRequest

**Description**: Represents a detected invoice request from WhatsApp/Gmail message. Transient entity (not persisted in vault, only in watcher memory until processed).

**Attributes**:
- `source_channel`: string (enum: "whatsapp", "gmail") - Channel where request originated
- `source_message_id`: string - Unique message identifier from channel
- `message_content`: string - Full message text
- `detected_at`: datetime (ISO 8601) - When watcher detected the invoice request
- `client_name`: string (nullable) - Extracted client name
- `amount`: float (nullable) - Extracted invoice amount in USD
- `description`: string (nullable) - Extracted service description
- `due_date`: date (nullable) - Extracted due date (ISO 8601 date format)
- `extraction_confidence`: string (enum: "high", "low") - Whether all required fields extracted

**Validation Rules**:
- `source_channel` MUST be "whatsapp" or "gmail"
- `source_message_id` MUST be non-empty string
- `amount` IF present MUST be > 0.00
- `due_date` IF present MUST be >= today (no past invoices)
- `extraction_confidence` = "high" IF client_name AND amount AND description all present, else "low"

**Relationships**:
- Creates → ApprovalRequest (1:1)
- Creates → DraftInvoice in Odoo (1:1)

#### Entity 2: ApprovalRequest

**Description**: File-based entity in vault representing pending invoice approval. Persisted as YAML file in /Pending_Approval, /Approved, /Rejected, or /Done.

**Attributes** (YAML front-matter):
- `type`: string (constant: "invoice_approval")
- `odoo_invoice_id`: integer - Odoo account.move record ID
- `odoo_invoice_url`: string - Direct link to invoice in Odoo web UI
- `client_name`: string - Client/partner name
- `amount`: float - Invoice amount in USD
- `currency`: string (default: "USD")
- `description`: string - Service/product description
- `due_date`: date (ISO 8601) - Invoice due date
- `source_channel`: string (enum: "whatsapp", "gmail")
- `source_message_id`: string - Original message identifier
- `request_date`: datetime (ISO 8601) - When approval request created
- `approval_status`: string (enum: "pending", "approved", "rejected")
- `confirmed_at`: datetime (nullable, ISO 8601) - When invoice confirmed in Odoo
- `odoo_invoice_status`: string (enum: "draft", "posted", "cancelled")
- `error_log`: string (nullable) - Error message if confirmation failed
- `needs_review`: list[string] - List of issues (e.g., ["missing_amount", "invalid_date"])

**Validation Rules**:
- `odoo_invoice_id` MUST be positive integer
- `amount` MUST be > 0.00
- `currency` MUST be "USD" (multi-currency not supported in MVP)
- `due_date` MUST be >= today
- `approval_status` MUST be one of: pending | approved | rejected
- `odoo_invoice_status` MUST be one of: draft | posted | cancelled

**State Machine**:
```
[Created] → pending (in /Pending_Approval)
           ↓
    [User moves file]
           ↓
    ┌──────┴──────┐
    ↓             ↓
approved        rejected
(in /Approved)  (in /Rejected)
    ↓             ↓
[Watcher detects]
    ↓             ↓
[Confirm invoice] [Cancel invoice]
    ↓             ↓
confirmed_at set  error_log set
status=posted     status=cancelled
    ↓             ↓
[Move to /Done]   [Move to /Done]
```

**Relationships**:
- Created by → InvoiceRequest (1:1)
- References → DraftInvoice in Odoo (via odoo_invoice_id)
- Creates → BankTransactionEntry (1:1 after confirmation)

#### Entity 3: BankTransactionEntry

**Description**: Row in Bank_Transactions.md markdown table representing a financial transaction. Links vault audit trail to Odoo financial records.

**Attributes** (markdown table columns + YAML metadata):
- `date`: date (ISO 8601) - Transaction date
- `client_name`: string - Client/partner name
- `amount`: float - Transaction amount in USD
- `currency`: string (default: "USD")
- `description`: string - Service/product description
- `transaction_type`: string (enum: "invoice", "payment", "expense")
- `status`: string (enum: "pending_approval", "invoiced", "paid", "rejected")
- `odoo_invoice_id`: integer (nullable) - Links to Odoo account.move
- `odoo_payment_id`: integer (nullable) - Links to Odoo account.payment
- `odoo_invoice_url`: string (nullable) - Direct link to invoice in Odoo
- `invoice_confirmed_at`: datetime (nullable, ISO 8601) - When invoice posted
- `payment_date`: date (nullable, ISO 8601) - When payment received
- `payment_status`: string (nullable, enum: "unpaid", "partial", "paid")

**Validation Rules**:
- `date` MUST be valid date (not future date for historical entries)
- `amount` MUST be > 0.00
- `status` MUST be one of: pending_approval | invoiced | paid | rejected
- IF `status` = "invoiced" THEN `odoo_invoice_id` MUST be present
- IF `payment_status` = "paid" THEN `payment_date` MUST be present
- IF `payment_date` present THEN `odoo_payment_id` SHOULD be present (exception: manual payments outside Odoo)

**State Machine**:
```
[Created] → pending_approval (draft invoice created in Odoo)
           ↓
    [Approval workflow]
           ↓
    ┌──────┴──────┐
    ↓             ↓
invoiced        rejected
(invoice posted) (invoice cancelled)
    ↓
[Payment received]
    ↓
payment_status = paid
odoo_payment_id set
```

**Relationships**:
- Created by → ApprovalRequest confirmation (1:1)
- References → OdooInvoice (via odoo_invoice_id)
- References → OdooPayment (via odoo_payment_id)

#### Entity 4: OdooInvoice (External - account.move)

**Description**: External entity in Odoo database. Not persisted in vault (only referenced via ID and URL).

**Key Fields** (read-only from vault perspective):
- `id`: integer - Odoo record ID
- `partner_id`: integer - res.partner record ID
- `move_type`: string (constant: "out_invoice" for customer invoices)
- `invoice_date`: date - Invoice issue date
- `invoice_date_due`: date - Payment due date
- `invoice_line_ids`: list - Line items with product/service, quantity, price
- `state`: string (enum: "draft", "posted", "cancel")
- `payment_state`: string (enum: "not_paid", "in_payment", "paid", "partial", "reversed")
- `amount_total`: float - Total invoice amount including tax
- `amount_residual`: float - Remaining unpaid amount

**State Transitions** (controlled via XML-RPC):
```
draft → posted (via action_post())
      ↓
   [Payment registered]
      ↓
payment_state: not_paid → partial → paid
```

**Operations**:
- **Create**: `execute_kw('account.move', 'create', [{...}])`
- **Post**: `execute_kw('account.move', 'action_post', [[invoice_id]])`
- **Cancel**: `execute_kw('account.move', 'button_cancel', [[invoice_id]])`
- **Read**: `execute_kw('account.move', 'read', [[invoice_id], ['state', 'amount_total', ...]])`

#### Entity 5: OdooPayment (External - account.payment)

**Description**: External entity in Odoo database representing payment against invoice. Created via account.payment.register wizard.

**Key Fields**:
- `id`: integer - Odoo record ID
- `partner_id`: integer - res.partner record ID (must match invoice)
- `amount`: float - Payment amount
- `payment_date`: date - Date payment received
- `payment_type`: string (constant: "inbound" for customer payments)
- `partner_type`: string (constant: "customer")
- `journal_id`: integer - Payment journal (bank/cash account)
- `state`: string (enum: "draft", "posted", "cancel")

**Operations**:
- **Create via wizard**:
  ```python
  wizard_id = execute_kw('account.payment.register', 'create', [{
      'amount': 1200.00,
      'payment_date': '2026-02-25',
      'communication': 'Payment for invoice INV/2026/0042'
  }])
  # Set invoice context
  execute_kw('account.payment.register', 'action_create_payments', [[wizard_id]],
             {'active_ids': [invoice_id], 'active_model': 'account.move'})
  ```

### API Contracts

**Deliverable**: `/contracts/` directory with API specifications for OdooClient, approval request schema, Bank_Transactions.md schema.

#### Contract 1: OdooClient Interface

**File**: `contracts/odoo_client_interface.md`

**Purpose**: Define Python class interface for odoo_client.py XML-RPC wrapper.

**Class**: `OdooClient`

**Constructor**:
```python
def __init__(
    self,
    url: str,          # Odoo instance URL (e.g., "http://localhost:8069")
    db: str,           # Database name (e.g., "odoo_production")
    username: str,     # Odoo user email/login
    password: str      # Odoo user password or API key
) -> None:
    """
    Initialize Odoo XML-RPC client with credentials.

    Raises:
        AuthenticationError: If credentials invalid
        ConnectionError: If Odoo instance unreachable
    """
```

**Methods**:

```python
def authenticate(self) -> int:
    """
    Authenticate with Odoo and return user ID (uid).

    Returns:
        int: User ID for authenticated session

    Raises:
        AuthenticationError: If credentials invalid
        ConnectionError: If connection fails
    """

def find_partner(self, name: str, create_if_missing: bool = False) -> int | None:
    """
    Search for partner by name using fuzzy matching.

    Args:
        name: Partner name to search (e.g., "Acme Corp")
        create_if_missing: If True, create partner if not found

    Returns:
        int: Partner ID if found/created, None if not found and create_if_missing=False

    Raises:
        OdooAPIError: If search/create fails
    """

def create_invoice(
    self,
    partner_id: int,
    invoice_date: str,      # ISO 8601 date: "2026-02-22"
    due_date: str,          # ISO 8601 date: "2026-03-01"
    description: str,
    amount: float,
    currency: str = "USD"
) -> dict:
    """
    Create draft invoice in Odoo.

    Args:
        partner_id: Odoo res.partner ID
        invoice_date: Invoice issue date (ISO 8601)
        due_date: Payment due date (ISO 8601)
        description: Service/product description (used as line item name)
        amount: Invoice amount (single line item)
        currency: Currency code (default: USD)

    Returns:
        dict: {
            'id': int,              # Odoo invoice ID
            'name': str,            # Invoice number (e.g., "INV/2026/0042")
            'state': 'draft',
            'amount_total': float,
            'invoice_url': str      # Direct link to invoice in Odoo web UI
        }

    Raises:
        ValidationError: If input data invalid (amount <= 0, invalid date, etc.)
        OdooAPIError: If invoice creation fails
    """

def post_invoice(self, invoice_id: int) -> dict:
    """
    Confirm invoice (change state from draft to posted).

    Args:
        invoice_id: Odoo account.move ID

    Returns:
        dict: {
            'id': int,
            'name': str,            # Invoice number
            'state': 'posted',
            'payment_state': 'not_paid',
            'amount_total': float
        }

    Raises:
        NotFoundError: If invoice_id doesn't exist
        InvalidStateError: If invoice not in draft state
        OdooAPIError: If posting fails
    """

def cancel_invoice(self, invoice_id: int) -> dict:
    """
    Cancel invoice (change state to cancelled).

    Args:
        invoice_id: Odoo account.move ID

    Returns:
        dict: {
            'id': int,
            'state': 'cancel'
        }

    Raises:
        NotFoundError: If invoice_id doesn't exist
        InvalidStateError: If invoice already posted
        OdooAPIError: If cancellation fails
    """

def register_payment(
    self,
    invoice_id: int,
    amount: float,
    payment_date: str,      # ISO 8601 date
    journal_id: int | None = None
) -> dict:
    """
    Register payment against invoice using account.payment.register wizard.

    Args:
        invoice_id: Odoo account.move ID
        amount: Payment amount (can be partial)
        payment_date: Date payment received (ISO 8601)
        journal_id: Payment journal ID (default: first bank journal)

    Returns:
        dict: {
            'payment_id': int,      # Odoo account.payment ID
            'invoice_id': int,
            'amount': float,
            'payment_state': str,   # 'paid' if full, 'partial' if partial
            'amount_residual': float # Remaining unpaid amount
        }

    Raises:
        NotFoundError: If invoice_id doesn't exist
        InvalidStateError: If invoice not in posted state
        ValidationError: If amount > remaining invoice balance
        OdooAPIError: If payment registration fails
    """

def get_invoice_status(self, invoice_id: int) -> dict:
    """
    Get current invoice state and payment status.

    Args:
        invoice_id: Odoo account.move ID

    Returns:
        dict: {
            'id': int,
            'name': str,            # Invoice number
            'state': str,           # draft | posted | cancel
            'payment_state': str,   # not_paid | partial | paid
            'amount_total': float,
            'amount_residual': float
        }

    Raises:
        NotFoundError: If invoice_id doesn't exist
        OdooAPIError: If read fails
    """
```

**Error Classes**:
```python
class OdooAPIError(Exception):
    """Base exception for Odoo API errors."""

class AuthenticationError(OdooAPIError):
    """Raised when authentication fails."""

class ConnectionError(OdooAPIError):
    """Raised when connection to Odoo fails."""

class NotFoundError(OdooAPIError):
    """Raised when record not found."""

class InvalidStateError(OdooAPIError):
    """Raised when operation invalid for current record state."""

class ValidationError(OdooAPIError):
    """Raised when input validation fails."""
```

#### Contract 2: Approval Request File Schema

**File**: `contracts/approval_request_schema.yaml`

**Purpose**: Define YAML front-matter structure for invoice approval request files.

```yaml
# Schema for INVOICE_REQUEST_*.md files in /Pending_Approval

type: invoice_approval                          # Constant (identifies file type)

odoo_invoice_id: integer                        # Required: Odoo account.move ID
odoo_invoice_url: string                        # Required: Direct link to invoice in Odoo web UI
                                                # Format: http://{ODOO_URL}/web#id={id}&model=account.move&view_type=form

client_name: string                             # Required: Client/partner name
amount: float                                   # Required: Invoice amount (USD)
currency: string                                # Required: Currency code (default: "USD")
description: string                             # Required: Service/product description
due_date: date                                  # Required: ISO 8601 date (YYYY-MM-DD)

source_channel: enum                            # Required: "whatsapp" | "gmail"
source_message_id: string                       # Required: Original message identifier
request_date: datetime                          # Required: ISO 8601 timestamp (YYYY-MM-DDTHH:MM:SSZ)

approval_status: enum                           # Required: "pending" | "approved" | "rejected"
                                                # State transitions:
                                                #   - Created with "pending"
                                                #   - Set to "approved" when moved to /Approved
                                                #   - Set to "rejected" when moved to /Rejected

confirmed_at: datetime | null                   # Optional: ISO 8601 timestamp when invoice confirmed
odoo_invoice_status: enum                       # Required: "draft" | "posted" | "cancelled"
                                                # State transitions:
                                                #   - Created with "draft"
                                                #   - Updated to "posted" after confirmation
                                                #   - Updated to "cancelled" if rejected

error_log: string | null                        # Optional: Error message if confirmation failed
needs_review: list[string]                      # Optional: List of validation issues
                                                # Possible values: ["missing_amount", "missing_client",
                                                #                   "missing_description", "invalid_date"]

# Validation Rules:
# - odoo_invoice_id > 0
# - amount > 0.00
# - currency = "USD" (MVP constraint)
# - due_date >= today
# - source_channel in ["whatsapp", "gmail"]
# - approval_status in ["pending", "approved", "rejected"]
# - odoo_invoice_status in ["draft", "posted", "cancelled"]

# Example:
# ---
# type: invoice_approval
# odoo_invoice_id: 42
# odoo_invoice_url: "http://localhost:8069/web#id=42&model=account.move&view_type=form"
# client_name: "Acme Corp"
# amount: 1200.00
# currency: "USD"
# description: "Web development services"
# due_date: "2026-02-28"
# source_channel: "whatsapp"
# source_message_id: "msg_12345"
# request_date: "2026-02-22T14:30:00Z"
# approval_status: "pending"
# confirmed_at: null
# odoo_invoice_status: "draft"
# error_log: null
# needs_review: []
# ---
```

#### Contract 3: Bank_Transactions.md Schema Extension

**File**: `contracts/bank_transactions_schema.yaml`

**Purpose**: Document extended schema for Bank_Transactions.md entries with Odoo integration fields.

```yaml
# Extended schema for Bank_Transactions.md entries
# Format: YAML front-matter + Markdown table

# YAML Front-matter (global file metadata):
version: "2.0"                                  # Schema version (v1.0 = Bronze, v2.0 = Odoo integration)
last_updated: datetime                          # ISO 8601 timestamp of last modification

# Table Columns (each row represents a transaction):
date: date                                      # Required: Transaction date (ISO 8601: YYYY-MM-DD)
client_name: string                             # Required: Client/partner name
amount: float                                   # Required: Transaction amount (always positive)
currency: string                                # Required: Currency code (default: "USD")
description: string                             # Required: Service/product description
transaction_type: enum                          # Required: "invoice" | "payment" | "expense"

# Odoo Integration Fields (NEW in v2.0):
status: enum                                    # Required: "pending_approval" | "invoiced" | "paid" | "rejected"
                                                # State transitions:
                                                #   - "pending_approval": Draft invoice created, awaiting approval
                                                #   - "invoiced": Invoice confirmed (posted) in Odoo
                                                #   - "paid": Payment registered in Odoo
                                                #   - "rejected": Invoice cancelled/deleted

odoo_invoice_id: integer | null                 # Optional: Odoo account.move ID (null if no invoice)
odoo_payment_id: integer | null                 # Optional: Odoo account.payment ID (null if unpaid)
odoo_invoice_url: string | null                 # Optional: Direct link to invoice in Odoo web UI

invoice_confirmed_at: datetime | null           # Optional: ISO 8601 timestamp when invoice posted
payment_date: date | null                       # Optional: ISO 8601 date when payment received
payment_status: enum | null                     # Optional: "unpaid" | "partial" | "paid"

# Validation Rules:
# - date <= today (no future transactions for historical entries)
# - amount > 0.00
# - currency = "USD" (MVP constraint)
# - status in ["pending_approval", "invoiced", "paid", "rejected"]
# - IF status = "invoiced" THEN odoo_invoice_id MUST NOT be null
# - IF status = "paid" THEN payment_date MUST NOT be null
# - IF payment_date NOT null THEN odoo_payment_id SHOULD NOT be null (exception: manual payments)
# - IF payment_status = "paid" THEN payment_date MUST NOT be null

# Example Table Row (markdown format):
# | Date       | Client     | Amount   | Currency | Description          | Type    | Status   | Odoo Invoice ID | Odoo Payment ID | Invoice Confirmed At | Payment Date | Payment Status |
# |------------|------------|----------|----------|----------------------|---------|----------|-----------------|-----------------|----------------------|--------------|----------------|
# | 2026-02-22 | Acme Corp  | 1200.00  | USD      | Web dev services     | invoice | invoiced | 42              | null            | 2026-02-23T10:15:00Z | null         | unpaid         |
# | 2026-02-25 | Acme Corp  | 1200.00  | USD      | Payment received     | payment | paid     | 42              | 15              | 2026-02-23T10:15:00Z | 2026-02-25   | paid           |

# Backward Compatibility:
# - Existing entries without Odoo fields remain valid (null values default)
# - Schema version field allows detection of old vs. new format
# - Tools MUST handle missing Odoo fields gracefully (treat as null)
```

### Quickstart Guide

**Deliverable**: `quickstart.md` with step-by-step setup instructions for local Odoo instance and integration testing.

**Contents**:
1. **Odoo Installation** (local Docker or native install)
2. **Database Setup** (create test database, install accounting modules)
3. **User Configuration** (create API user with invoice/payment permissions)
4. **Environment Variables** (.env file configuration)
5. **Connection Testing** (verify XML-RPC authentication)
6. **Sample Data Setup** (create test partner records)
7. **Integration Testing** (create draft invoice, confirm, register payment)
8. **Troubleshooting** (common errors and solutions)

**Phase 1 Complete**: Data models defined, API contracts specified, quickstart guide created. Ready for task breakdown.

---

## Phase 2: Implementation Phases (Overview)

**Note**: Phase 2 detailed task breakdown is generated by `/sp.tasks` command, not `/sp.plan`. This section provides high-level phase organization for guidance.

### Implementation Strategy

**MVP Approach**: Implement user stories in priority order (P1 → P2 → P3) as independent, testable slices.

**Phase Organization**:

1. **Phase 1: Foundation** (T001-T020)
   - Environment setup (.env configuration, Odoo instance verification)
   - OdooClient implementation (authentication, error handling, basic CRUD)
   - Utils implementation (connection pooling, retry logic, partner matching)
   - Unit tests with mocked XML-RPC responses

2. **Phase 2: Invoice Request Detection (User Story 1 - P1)** (T021-T040)
   - Invoice request watcher (WhatsApp/Gmail message monitoring)
   - Extract invoice details skill (regex-based extraction)
   - Create draft invoice skill (OdooClient wrapper)
   - Generate approval request skill (YAML file creation)
   - Bank_Transactions.md entry creation
   - Integration tests (message → draft → approval file)

3. **Phase 3: Invoice Confirmation (User Story 2 - P2)** (T041-T060)
   - Invoice approval watcher (/Approved directory monitoring)
   - Confirm invoice skill (action_post() wrapper)
   - Bank_Transactions.md update (status: pending_approval → invoiced)
   - Approval file metadata update (confirmed_at, status)
   - File movement (/Approved → /Done)
   - Error handling (missing invoice, deleted draft, /Needs_Action notifications)
   - Integration tests (approval → confirmation → audit trail)

4. **Phase 4: Payment Recording (User Story 3 - P3)** (T061-T080)
   - Payment update watcher (Bank_Transactions.md file monitoring)
   - Record payment skill (register_payment wrapper)
   - Bank_Transactions.md update (odoo_payment_id, payment_status)
   - Partial payment handling (amount < invoice total)
   - Integration tests (payment update → Odoo sync → status update)

5. **Phase 5: End-to-End Verification** (T081-T100)
   - Manual acceptance testing (real Odoo instance, real messages)
   - Performance testing (invoice creation time, confirmation time)
   - Error scenario testing (Odoo unreachable, invalid credentials, concurrent requests)
   - Documentation (user guide, troubleshooting, maintenance procedures)

**Task Estimation**: ~100 tasks total. MVP (Phases 1-3) = ~60 tasks. Full implementation (Phases 1-5) = ~100 tasks.

**Dependencies**:
- Phases 2-5 depend on Phase 1 (foundation)
- Phase 3 depends on Phase 2 (invoice confirmation requires draft creation)
- Phase 4 depends on Phase 3 (payment recording requires confirmed invoices)

---

## Integration Points

### 1. Vault Integration

**Files Modified**:
- `AI_Employee_Vault/Bank_Transactions.md` - Add odoo_invoice_id, odoo_payment_id, status columns
- `AI_Employee_Vault/.env` (project root) - Add ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD

**Files Created**:
- `AI_Employee_Vault/Pending_Approval/INVOICE_REQUEST_*.md` - Approval request files
- `AI_Employee_Vault/Logs/odoo-integration.log` - Append-only JSON lines log
- `AI_Employee_Vault/Needs_Action/SESSION_EXPIRED_odoo.md` - Credential failure notifications

### 2. Watchdog Integration

**Existing**: `phase-3-gold/orchestrator/watchdog_loop.py` (main sentinel orchestrator)

**New Watchers**:
- `invoice_request_watcher.py` - Monitor WhatsApp/Gmail message events
- `invoice_approval_watcher.py` - Monitor /Approved directory for file movements
- `payment_update_watcher.py` - Monitor Bank_Transactions.md for payment_status changes

**Integration Pattern**: Add new watcher instances to `SENTINELS` list in watchdog_loop.py. Each watcher implements standard interface: `start()`, `stop()`, `on_event()`.

### 3. MCP Tools Integration

**Required MCP Tools** (assumed available from previous phases):
- `mcp-filesystem`: Read/write Bank_Transactions.md, create/move approval files
- `mcp-whatsapp` (or equivalent): Access WhatsApp message content
- `mcp-gmail` (or equivalent): Access Gmail message content

**New MCP Tool** (optional future enhancement):
- `mcp-odoo`: Native Odoo MCP server (if available, replaces custom odoo_client.py)

### 4. Skills Integration

**Skills Pattern**: Follow existing pattern from social media integration (`phase-3-gold/social/skills/`).

**New Skills**:
- `extract_invoice_details.py` - Claude skill for NLP extraction
- `create_draft_invoice.py` - Claude skill wrapping odoo_client.create_invoice()
- `generate_approval_request.py` - Claude skill for YAML file generation
- `confirm_invoice.py` - Claude skill wrapping odoo_client.post_invoice()
- `record_payment.py` - Claude skill wrapping odoo_client.register_payment()

**Skill Invocation**: Claude agent calls skills via Agent SDK. Skills return structured output (dicts) for downstream processing.

---

## Testing Strategy

### Unit Tests

**Framework**: pytest

**Coverage**:
- `test_odoo_client.py`: Mock XML-RPC responses, test authentication, CRUD operations, error handling
- `test_invoice_workflows.py`: Mock OdooClient, test skill orchestration (extract → create → approve → confirm)
- `test_watchers.py`: Mock file system events, test watcher event detection and signal generation

**Mocking Strategy**: Use `unittest.mock` to mock xmlrpc.client.ServerProxy. Simulate Odoo responses (success, errors, fault codes).

### Integration Tests

**Prerequisites**: Local Odoo v19 instance with test database

**Test Cases**:
1. **End-to-end invoice creation**: Send test message → verify draft in Odoo → verify approval file in /Pending_Approval → verify Bank_Transactions.md entry
2. **Approval workflow**: Move approval file to /Approved → verify invoice posted in Odoo → verify Bank_Transactions.md status = "invoiced"
3. **Payment recording**: Update Bank_Transactions.md with payment_date → verify payment record in Odoo → verify invoice payment_state = "paid"
4. **Error scenarios**: Disconnect Odoo → verify retry logic → verify /Needs_Action notification

### Manual Acceptance Testing

**Test Scenarios** (from spec acceptance criteria):
- P1: Invoice request via WhatsApp with all details → draft invoice + approval request + Bank_Transactions.md entry
- P1: Invoice request via Gmail missing amount → partial draft + [NEEDS REVIEW] flag
- P2: Approval request moved to /Approved → invoice posted + Bank_Transactions.md updated + file moved to /Done
- P2: Approval request moved to /Rejected → invoice cancelled + transaction logged as rejected
- P3: Bank_Transactions.md payment_status updated to "Paid" → payment record created + invoice payment_state = "paid"
- P3: Partial payment recorded → payment record with partial amount + invoice payment_state = "in_payment"

---

## Deployment Considerations

### Local Odoo Setup

**Installation Options**:
1. **Docker Compose** (recommended for development):
   ```bash
   docker run -d -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres --name db postgres:13
   docker run -p 8069:8069 --name odoo --link db:db -t odoo:19.0
   ```

2. **Native Install** (Ubuntu/Debian):
   ```bash
   sudo apt install postgresql odoo
   sudo service odoo start
   ```

**Configuration**:
- Access Odoo at http://localhost:8069
- Create database "odoo_production" (or custom name)
- Install modules: `account`, `account_invoicing`, `base`
- Create API user with Groups: "Invoicing & Payments / Billing Administrator"

### Environment Variables

**Location**: `phase-1-bronze/.env` (project root)

**Required Variables**:
```bash
# Odoo Connection
ODOO_URL=http://localhost:8069
ODOO_DB=odoo_production
ODOO_USER=admin@example.com
ODOO_PASSWORD=your_secure_password_here

# Optional: Odoo API Key (v14+)
# ODOO_API_KEY=your_api_key_here
```

**Security**:
- `.env` already in `.gitignore` (Bronze phase)
- Use strong passwords (16+ characters, mixed case, numbers, symbols)
- Consider API keys instead of passwords (more secure, revocable)
- Restrict Odoo user permissions (invoicing only, not admin)

### Monitoring & Logs

**Log Files**:
- `AI_Employee_Vault/Logs/odoo-integration.log` - Append-only JSON lines
- `AI_Employee_Vault/Logs/social-executor.log` - Existing orchestrator log (add Odoo events)

**Log Format** (JSON lines):
```json
{"timestamp": "2026-02-22T14:30:00Z", "level": "INFO", "operation": "create_invoice", "odoo_invoice_id": 42, "success": true}
{"timestamp": "2026-02-22T14:31:00Z", "level": "ERROR", "operation": "post_invoice", "odoo_invoice_id": 42, "error": "Invoice not found", "fault_code": 404}
```

**Monitoring**:
- Dashboard.md updates (last invoice created, last payment recorded, error count)
- /Needs_Action notifications for failures (session expired, missing invoices, API errors)
- Periodic health check (test Odoo connection, verify credentials valid)

---

## Risks & Mitigations

### Risk 1: Odoo Instance Unavailable

**Impact**: Invoice creation/confirmation fails, payment recording blocked

**Mitigation**:
- Retry logic (3 attempts, exponential backoff)
- /Needs_Action notification after retries exhausted
- Approval files remain in /Approved for manual retry after Odoo restored
- Log all failures to odoo-integration.log for debugging

### Risk 2: Invalid Odoo Credentials

**Impact**: All operations fail with authentication error (fault code 100)

**Mitigation**:
- Connection test during startup (fail fast if credentials invalid)
- /Needs_Action critical notification (SESSION_EXPIRED_odoo.md)
- Dashboard.md status update (Odoo integration: OFFLINE)
- No automatic retries (requires user to fix .env and restart)

### Risk 3: Client Name Mismatch

**Impact**: Invoice creation fails if client name doesn't match existing res.partner record

**Mitigation**:
- Fuzzy name matching (name_search with ilike operator)
- [NEEDS REVIEW] flag in approval request if no match found (user creates partner manually before approving)
- Future enhancement: Auto-create partner with basic details (name, email from message)

### Risk 4: Concurrent Invoice Requests

**Impact**: Multiple messages processed simultaneously, potential race conditions

**Mitigation**:
- Odoo XML-RPC is stateless (no session conflicts)
- Unique approval request filenames (timestamp-based: INVOICE_REQUEST_20260222_143000.md)
- Bank_Transactions.md row-level granularity (append-only, no row updates during creation)

### Risk 5: Invoice Deleted Manually in Odoo

**Impact**: Confirmation fails if user deletes draft invoice in Odoo before approving in vault

**Mitigation**:
- Health check before confirmation (get_invoice_status())
- /Needs_Action notification if invoice missing (INVOICE_MISSING_*.md)
- Approval file moved to /Done with error_log metadata (prevents retry loops)

### Risk 6: Payment Amount Mismatch

**Impact**: Payment registration fails if amount > remaining invoice balance

**Mitigation**:
- Validation before register_payment() (check amount <= amount_residual)
- ValidationError raised if overpayment (caught and logged)
- User corrects amount in Bank_Transactions.md and re-saves to retry

---

## Performance Optimization

### Connection Pooling

**Strategy**: Reuse XML-RPC ServerProxy instances across requests (avoid connection overhead)

**Implementation**: Singleton OdooClient instance in watchdog_loop.py, shared across all watchers

### Batch Operations

**Strategy**: If multiple invoices created in short window, batch create calls (not applicable for MVP due to low volume)

**Future Enhancement**: Batch invoice creation if >10 requests queued

### Caching

**Strategy**: Cache res.partner search results (reduce API calls for repeated client names)

**Implementation**: In-memory LRU cache in partner_matcher.py (max 100 entries, 1-hour TTL)

### Timeout Handling

**Strategy**: Custom timeout transport for xmlrpc.client (prevent indefinite hangs)

**Implementation**: Override ServerProxy with custom timeout (120 seconds)

---

## Maintenance & Support

### Odoo Version Upgrades

**Impact**: Odoo v19 → v20+ may change account.move schema or API methods

**Mitigation**:
- Pin Odoo version in deployment (docker image tag: `odoo:19.0`)
- Version check during authentication (warn if Odoo version != 19.x)
- Integration tests detect breaking changes (fail if API responses change)

### Schema Evolution

**Bank_Transactions.md v2.0 → v3.0**:
- Add schema version field to YAML front-matter
- Backward compatibility: New tools handle v1.0 and v2.0 formats
- Migration script: Detect v1.0 entries, add default Odoo fields (null values)

**Approval Request Schema**:
- Version field in YAML front-matter (`schema_version: "1.0"`)
- Future fields added as optional (nullable) to maintain backward compatibility

### Troubleshooting Guides

**Common Issues**:
1. Authentication failed → Check ODOO_USER, ODOO_PASSWORD in .env
2. Connection timeout → Verify Odoo instance running (docker ps, service status)
3. Invoice not found → Check if draft deleted in Odoo, create /Needs_Action notification
4. Partner not found → Create partner in Odoo manually, retry approval
5. Payment amount too large → Check remaining invoice balance, correct amount in Bank_Transactions.md

**Debug Steps**:
1. Check odoo-integration.log for detailed error messages and stack traces
2. Test XML-RPC connection manually (python3 -c "import xmlrpc.client; ...")
3. Verify Odoo user permissions (Groups: Invoicing & Payments / Billing Administrator)
4. Check Odoo web UI (http://localhost:8069) for invoice/payment records

---

## Success Metrics

**From Specification Success Criteria**:

- **SC-001**: Invoice creation time < 30 seconds (target: 90% time reduction from 5 minutes manual entry)
  - **Measurement**: Log timestamp_start (message detection) and timestamp_end (approval file created), calculate delta

- **SC-002**: 90% extraction accuracy for well-formed invoice requests
  - **Measurement**: Manual review sample (50 requests), count successful extractions vs. [NEEDS REVIEW] flags

- **SC-003**: 100% audit trail traceability (vault ↔ Odoo)
  - **Measurement**: Verify every Bank_Transactions.md entry has odoo_invoice_id, every Odoo invoice referenced in vault

- **SC-004**: Graceful failure handling (retry 3x, notify user within 1 minute)
  - **Measurement**: Simulate Odoo downtime, verify retries logged and /Needs_Action notification created within 60 seconds

- **SC-005**: 2-click approval workflow (view Odoo link, move file)
  - **Measurement**: User timing study (5 sample approvals), verify average < 3 clicks

- **SC-006**: 30-second sync time for payment updates
  - **Measurement**: Log timestamp of Bank_Transactions.md file modification and timestamp of Odoo payment record creation, calculate delta

- **SC-007**: 100% local-first compliance (self-hosted Odoo)
  - **Measurement**: Code review (verify ODOO_URL validation enforces localhost/local IP), deployment review (verify Odoo not cloud SaaS)

**Monitoring Dashboard**:
- Total invoices created (lifetime counter)
- Total invoices confirmed (lifetime counter)
- Total payments recorded (lifetime counter)
- Average invoice creation time (rolling 7-day average)
- Error rate (failed operations / total operations, rolling 7-day)
- Last successful operation timestamp
- Odoo connection status (ONLINE / OFFLINE)

---

## Constitution Re-Check (Post-Design)

*Re-validation after Phase 1 design complete*

### Principle I: Four-Layer Architecture ✅ PASS

**Design Validation**:
- Brain: Skills in `phase-3-gold/skills/` contain all business logic (extraction, decision to create/confirm)
- Memory: Vault files (Bank_Transactions.md, approval requests, logs) are authoritative source
- Senses: Watchers in `phase-3-gold/orchestrator/` detect events, no decision logic
- Hands: odoo_client.py performs external actions (XML-RPC calls), no business logic

**No violations introduced by design.**

### Principle II: Local-First Data Sovereignty ✅ PASS

**Design Validation**:
- Vault remains authoritative (Bank_Transactions.md is source of truth for audit trail)
- Odoo is self-hosted locally (ODOO_URL validation enforces localhost/local IP)
- No cloud dependencies introduced

**No violations introduced by design.**

### Principle III: Secrets Hygiene ✅ PASS

**Design Validation**:
- Credentials in .env only (ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD)
- No secrets in vault files (approval requests, Bank_Transactions.md, logs)
- odoo_client.py uses os.getenv() for credential retrieval
- No hardcoded credentials in source code

**No violations introduced by design.**

### Principle IV: Human-in-the-Loop (HITL) Safety Gate ✅ PASS

**Design Validation**:
- Invoice confirmation requires manual file movement (/Pending_Approval → /Approved)
- No bypass paths (confirmation code checks file location before action_post())
- Error recovery creates /Needs_Action notifications (no auto-retry for HITL actions)

**No violations introduced by design.**

### Principle V: Modular Agent Skills ✅ PASS

**Design Validation**:
- 5 discrete skills: extract_invoice_details, create_draft_invoice, generate_approval_request, confirm_invoice, record_payment
- Each skill has single responsibility (extraction, creation, approval, confirmation, payment)
- Structured I/O (typed dicts for inputs/outputs)
- No shared state (skills are pure functions or stateless classes)

**No violations introduced by design.**

### Principle VI: Ralph Wiggum Autonomous Loop ✅ PASS

**Design Validation**:
- Watch → Read → Decide → Act → Write pattern implemented in watcher event handlers
- HITL gate positioned between Decide and Act (for invoice confirmation)
- Errors written to /Logs/ and /Needs_Action/ before loop continues

**No violations introduced by design.**

**Final Verdict**: All constitution principles validated. Design ready for implementation (Phase 2: Task breakdown via `/sp.tasks`).

---

## Next Steps

1. **Agent Context Update**: Run `.specify/scripts/bash/update-agent-context.sh claude` to add Odoo integration technologies to Claude's context
2. **Task Breakdown**: Execute `/sp.tasks` command to generate detailed task list (tasks.md) with acceptance criteria
3. **Implementation**: Execute `/sp.implement` command to build Odoo integration following task sequence
4. **Verification**: Manual acceptance testing with real Odoo instance and sample invoice requests

---

**Plan Status**: ✅ COMPLETE

**Deliverables**:
- [X] Technical Context defined
- [X] Constitution Check passed (all 6 principles)
- [X] Research complete (research.md with Odoo XML-RPC patterns)
- [X] Data Model defined (5 entities: InvoiceRequest, ApprovalRequest, BankTransactionEntry, OdooInvoice, OdooPayment)
- [X] API Contracts specified (OdooClient interface, approval request schema, Bank_Transactions.md schema)
- [X] Project Structure documented (source code layout, integration points)
- [X] Testing Strategy defined (unit tests, integration tests, acceptance tests)
- [X] Deployment guide outlined (Odoo setup, environment variables, monitoring)
- [X] Risk analysis complete (6 risks with mitigations)
- [X] Success metrics defined (7 measurable outcomes from spec)
- [X] Constitution re-check passed (post-design validation)

**Ready for**: Task generation (`/sp.tasks`) and implementation (`/sp.implement`)
