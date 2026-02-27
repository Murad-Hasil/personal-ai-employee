# Feature Specification: Odoo Financial Integration

**Feature Branch**: `004-odoo-financial-integration`
**Created**: 2026-02-22
**Status**: Draft
**Input**: User description: "Create the technical specification for the Odoo Financial Integration (Gold Tier).

SCOPE:
1. Technology: Implement a real Odoo JSON-RPC client ('odoo_client.py') in 'phase-3-gold/orchestrator/'.
2. API Connection: Use the 'odoo-mcp' or direct Python 'xmlrpc.client' to connect to a local Odoo Community instance (v19+).
3. Data Mapping: Map 'Bank_Transactions.md' entries to Odoo 'account.move' (Invoices) and 'account.payment' models.
4. Automation: Implement logic to:
   - Detect 'Invoice Request' messages from WhatsApp/Gmail.
   - Generate a Draft Invoice in Odoo.
   - Create an Approval Request in /Pending_Approval with the Odoo Invoice URL.
5. Verification: Upon user move to /Approved, confirm the invoice in Odoo and log the Transaction ID to the audit log.

CONSTRAINTS:
- Use environment variables (ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD) in the .env file.
- Maintain strict local-first data principles; Odoo should be self-hosted/local.
- All code must reside in the '/phase-3-gold/orchestrator' directory."

## User Scenarios & Testing

### User Story 1 - Invoice Request Detection and Draft Creation (Priority: P1)

When a client sends an invoice request via WhatsApp or Gmail, the AI Employee automatically detects the request, extracts the relevant details (client name, amount, description, due date), and creates a draft invoice in Odoo. The user receives a notification in their vault with a link to review the draft invoice in Odoo before it is confirmed and sent to the client.

**Why this priority**: This is the core value proposition - automating the tedious process of manually creating invoices in Odoo when requests arrive via communication channels. Delivers immediate time savings and reduces manual data entry errors.

**Independent Test**: Can be fully tested by sending a test email/WhatsApp message with invoice details (e.g., "Please send invoice for $500 for consulting services, due March 1st") and verifying that: (1) a draft invoice appears in Odoo with correct details, (2) an approval request file appears in /Pending_Approval/ with the Odoo invoice URL, and (3) the Bank_Transactions.md file is updated with a pending entry.

**Acceptance Scenarios**:

1. **Given** a WhatsApp message arrives containing "Please invoice me for $1,200 for web development services, due Feb 28th", **When** the invoice request watcher processes the message, **Then** a draft invoice is created in Odoo with amount=$1,200, description="web development services", due_date="2026-02-28", and an approval request file is created in /Pending_Approval/ with the Odoo invoice URL.

2. **Given** a Gmail message arrives with subject "Invoice Request - Monthly Retainer" and body containing client name, amount $3,000, and description, **When** the invoice request watcher processes the email, **Then** a draft invoice is created in Odoo with extracted details and an approval request appears in /Pending_Approval/.

3. **Given** a message arrives without a clear amount or description, **When** the invoice request watcher processes it, **Then** the system creates a partial draft with available information and flags the approval request with [NEEDS REVIEW: missing amount/description] so the user can manually complete the details in Odoo before approving.

---

### User Story 2 - Invoice Confirmation and Transaction Logging (Priority: P2)

After reviewing the draft invoice in Odoo (via the approval request link), the user moves the approval request file from /Pending_Approval/ to /Approved/. The AI Employee detects this approval, confirms the invoice in Odoo (changing status from Draft to Posted), and logs the transaction details to the Bank_Transactions.md audit trail with the Odoo invoice ID for reference.

**Why this priority**: Completes the HITL workflow by enabling the user to review and approve invoices before they are finalized. Ensures compliance with the constitution's safety gate principle and creates an auditable trail linking vault records to Odoo transactions.

**Independent Test**: Can be tested by manually creating a draft invoice in Odoo, creating a corresponding approval request file in /Pending_Approval/, moving it to /Approved/, and verifying that: (1) the invoice status in Odoo changes to "Posted", (2) Bank_Transactions.md is updated with the transaction entry including Odoo invoice ID, and (3) the approval file is moved to /Done/ with metadata updated.

**Acceptance Scenarios**:

1. **Given** an approval request file exists in /Pending_Approval/ with Odoo invoice ID 42, **When** the user moves the file to /Approved/, **Then** the invoice with ID 42 in Odoo is confirmed (status changes to Posted) and Bank_Transactions.md is updated with a new entry containing invoice ID, amount, date, and client name.

2. **Given** an approval request file is moved to /Approved/ but the referenced Odoo invoice has already been deleted, **When** the confirmation watcher processes the approval, **Then** the system creates an error notification in /Needs_Action/ explaining the invoice is missing and logs the error to the audit log without crashing.

3. **Given** an approval request file is moved to /Rejected/ instead of /Approved/, **When** the confirmation watcher processes the rejection, **Then** the draft invoice in Odoo is cancelled (or deleted based on user preference), the transaction is logged as "Rejected" in Bank_Transactions.md, and the file is moved to /Done/ with rejection metadata.

---

### User Story 3 - Payment Recording from Bank Transactions (Priority: P3)

When the user manually records a payment received in Bank_Transactions.md (marking an invoice as "Paid"), the AI Employee detects this update and automatically creates a corresponding payment record in Odoo linked to the invoice. This keeps Odoo's financial records in sync with the vault's audit trail without requiring duplicate data entry.

**Why this priority**: Eliminates double-entry of payment information between the vault and Odoo. While less urgent than invoice creation, it provides valuable workflow automation once the core invoice flow is established.

**Independent Test**: Can be tested by manually updating a transaction entry in Bank_Transactions.md to add payment_date and payment_status="Paid", then verifying that: (1) a payment record is created in Odoo linked to the invoice ID, (2) the invoice status in Odoo updates to "Paid", and (3) the Bank_Transactions.md entry is updated with the Odoo payment ID.

**Acceptance Scenarios**:

1. **Given** a Bank_Transactions.md entry exists for an invoice with status "Pending", **When** the user updates the entry to payment_status="Paid" and payment_date="2026-02-25", **Then** a payment record is created in Odoo with payment date, amount matching the invoice, and the invoice status updates to "Paid".

2. **Given** a Bank_Transactions.md entry is updated to payment_status="Paid" but references an Odoo invoice that doesn't exist, **When** the payment watcher processes the update, **Then** an error notification is created in /Needs_Action/ explaining the missing invoice and the payment is not recorded in Odoo.

3. **Given** a partial payment is recorded in Bank_Transactions.md (amount less than invoice total), **When** the payment watcher processes the update, **Then** a partial payment record is created in Odoo and the invoice status remains "Partially Paid" instead of "Paid".

---

### Edge Cases

- **What happens when Odoo instance is unreachable?**: The system should retry the connection up to 3 times with exponential backoff (5s, 15s, 30s), then create an error notification in /Needs_Action/ explaining the connection failure. The approval request file should remain in /Pending_Approval/ (or /Approved/ if during confirmation) so the user can retry manually once Odoo is accessible.

- **What happens when invoice request contains invalid data (e.g., negative amount, invalid date)?**: The system should create a draft invoice with the problematic field left blank or set to a safe default (e.g., amount=0.00, date=today), and flag the approval request with [NEEDS REVIEW: invalid amount/date detected] so the user can correct the data in Odoo before approving.

- **What happens when multiple invoice requests arrive simultaneously?**: Each request should be processed independently with unique draft invoices created in Odoo. The system should handle concurrent requests without race conditions or duplicate invoice creation.

- **What happens when user manually deletes a draft invoice in Odoo before approving it in the vault?**: When the approval file is moved to /Approved/, the system should detect the missing invoice and create an error notification in /Needs_Action/ explaining the invoice was deleted. The approval file should be moved to /Done/ with error metadata to prevent retries.

- **What happens when Bank_Transactions.md is corrupted or contains malformed entries?**: The system should validate the YAML/markdown structure before processing updates. If validation fails, create an error notification in /Needs_Action/ with details about the parsing error and skip processing until the file is corrected.

- **What happens when Odoo credentials in .env are invalid or expired?**: The system should detect authentication failures on the first API call, create a critical error notification in /Needs_Action/ prompting the user to update credentials, and suspend invoice processing until credentials are fixed.

## Requirements

### Functional Requirements

- **FR-001**: System MUST detect invoice request messages from WhatsApp and Gmail containing client name, amount, description, and optional due date.

- **FR-002**: System MUST extract invoice details from natural language messages using pattern matching or Claude API (amount with currency symbols, dates in common formats like "Feb 28" or "2026-02-28", client names, service descriptions).

- **FR-003**: System MUST create draft invoices in Odoo using the account.move model with status="draft" and populate fields: partner_id (client), invoice_line_ids (description and amount), invoice_date, invoice_date_due.

- **FR-004**: System MUST create approval request files in /Pending_Approval/ with YAML front-matter containing: odoo_invoice_id, odoo_invoice_url, client_name, amount, description, due_date, source_channel (whatsapp/gmail), request_date.

- **FR-005**: System MUST update Bank_Transactions.md with a new entry when a draft invoice is created, including: date, client_name, amount, description, status="pending_approval", odoo_invoice_id.

- **FR-006**: System MUST monitor /Approved/ directory for moved invoice approval request files using the existing watchdog pattern.

- **FR-007**: System MUST confirm invoices in Odoo by calling action_post() on the account.move record when approval file is moved to /Approved/, changing status from "draft" to "posted".

- **FR-008**: System MUST update Bank_Transactions.md entry status from "pending_approval" to "invoiced" after successful confirmation, adding confirmed_at timestamp.

- **FR-009**: System MUST move approval request file to /Done/ after successful confirmation and update YAML front-matter with: confirmed_at, odoo_invoice_status="posted".

- **FR-010**: System MUST handle approval rejections by cancelling or deleting draft invoices in Odoo when file is moved to /Rejected/, updating Bank_Transactions.md status to "rejected".

- **FR-011**: System MUST monitor Bank_Transactions.md for payment status updates (payment_status field changes to "Paid" or partial payment amounts).

- **FR-012**: System MUST create payment records in Odoo using the account.payment model when payment is recorded in Bank_Transactions.md, linking to the invoice via invoice_ids field.

- **FR-013**: System MUST update Bank_Transactions.md with odoo_payment_id after successful payment creation in Odoo.

- **FR-014**: System MUST authenticate to Odoo using environment variables: ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD loaded from .env file.

- **FR-015**: System MUST use Python's xmlrpc.client library to connect to Odoo JSON-RPC/XML-RPC API endpoints (/xmlrpc/2/common for authentication, /xmlrpc/2/object for model operations).

- **FR-016**: System MUST implement connection retry logic with exponential backoff (3 retries: 5s, 15s, 30s) for transient Odoo connection failures.

- **FR-017**: System MUST validate Odoo API responses for errors (e.g., faultCode, authentication failures, permission errors) and create error notifications in /Needs_Action/ with actionable error messages.

- **FR-018**: System MUST log all Odoo API interactions to /Logs/odoo-integration.log including: timestamp, operation (create/update/read), model, record_id, success/failure status.

- **FR-019**: System MUST validate all invoice data before sending to Odoo (amount > 0, valid date format, non-empty description) and flag invalid data in approval requests with [NEEDS REVIEW].

- **FR-020**: System MUST support partial payments by creating payment records with amount less than invoice total and updating invoice state to "in_payment" instead of "paid".

### Key Entities

- **Invoice Request**: Represents a detected request to create an invoice. Attributes: source_channel (whatsapp/gmail), message_content, client_name, amount, currency (default: USD), description, due_date, detected_at, odoo_invoice_id (after draft creation).

- **Approval Request**: File-based entity in vault representing a pending action requiring human review. Attributes: odoo_invoice_id, odoo_invoice_url, client_name, amount, description, due_date, source_channel, request_date, approval_status (pending/approved/rejected), confirmed_at.

- **Bank Transaction Entry**: Record in Bank_Transactions.md representing a financial transaction. Attributes: date, client_name, amount, currency, description, transaction_type (invoice/payment), status (pending_approval/invoiced/paid/rejected), odoo_invoice_id, odoo_payment_id, payment_date, payment_status.

- **Odoo Invoice (account.move)**: External entity in Odoo system representing a customer invoice. Key fields: id, partner_id (client), invoice_line_ids (line items with description and amount), invoice_date, invoice_date_due, state (draft/posted/paid), amount_total.

- **Odoo Payment (account.payment)**: External entity in Odoo system representing a payment against an invoice. Key fields: id, partner_id, amount, payment_date, invoice_ids (linked invoices), state (draft/posted), payment_type (inbound/outbound).

## Success Criteria

### Measurable Outcomes

- **SC-001**: Users can create and confirm invoices in Odoo by simply forwarding a client's invoice request message, without manually entering data into Odoo (reduces invoice creation time from 5 minutes to under 30 seconds including review).

- **SC-002**: System correctly extracts invoice details (amount, client, description, due date) from natural language messages with 90% accuracy for well-formed requests (clear amount, date, and description).

- **SC-003**: All invoice confirmations and payment records are logged to Bank_Transactions.md with Odoo IDs, creating a complete audit trail linking vault records to Odoo transactions (100% of transactions traceable).

- **SC-004**: System handles Odoo connection failures gracefully without data loss, retrying up to 3 times and notifying user of persistent failures within 1 minute of detection.

- **SC-005**: Users can review and approve/reject invoice drafts within 2 clicks (view Odoo link, move file to /Approved/ or /Rejected/) without leaving their file manager or vault interface.

- **SC-006**: Payment status updates in Bank_Transactions.md automatically sync to Odoo within 30 seconds of file save, eliminating duplicate data entry between systems.

- **SC-007**: System operates with self-hosted local Odoo instance without requiring cloud services or external API dependencies (100% local-first compliance).

## Assumptions

- **Odoo Installation**: User has Odoo Community Edition v19 or later installed and running locally (localhost or local network), with accounting modules configured (account, account_invoicing).

- **Odoo Access**: User has created an Odoo user account with API access permissions for creating and modifying invoices and payments (account.move.create, account.move.write, account.payment.create).

- **Client Master Data**: Client names mentioned in invoice requests already exist as partners (res.partner) in Odoo, or user will manually create them before confirming invoices. The system will use fuzzy matching to link client names to existing Odoo partners.

- **Invoice Line Items**: Invoices contain a single line item (description and amount). Multi-line invoices are out of scope for initial implementation; users can manually add additional lines in Odoo before confirming.

- **Currency**: All invoices use USD currency unless otherwise specified in the invoice request message. Multi-currency support is out of scope for initial implementation.

- **Tax Configuration**: Invoices are created without tax lines; user configures default taxes in Odoo settings or manually adds them to draft invoices before confirming.

- **Payment Method**: Payment records created in Odoo use the default payment method configured in Odoo settings. Payment method selection is out of scope for initial implementation.

- **Bank_Transactions.md Format**: The file follows a consistent YAML front-matter + markdown table format as established in previous phases (Bronze/Silver). The system will validate structure before processing.

- **Message Format**: Invoice request messages follow natural language patterns commonly used in business communication (e.g., "Please invoice for $X for Y service", "Send invoice - Amount: $X, Description: Y"). Highly unstructured or ambiguous messages may require manual review.

- **Conflict Resolution**: If multiple systems (user, AI, external integrations) modify Bank_Transactions.md simultaneously, file-based locking or git-style merge conflict detection will prevent data corruption. Users resolve conflicts manually.

## Dependencies

- **Existing Infrastructure**: Assumes Bronze and Silver phases are complete, providing:
  - Vault structure with /Pending_Approval/, /Approved/, /Rejected/, /Done/, /Needs_Action/ directories
  - Watchdog-based file monitoring infrastructure in phase-3-gold/orchestrator/
  - Bank_Transactions.md file initialized with proper schema
  - .env file loading mechanism for secrets management

- **External System**: Requires local Odoo Community Edition v19+ instance running and accessible via HTTP/HTTPS with XML-RPC enabled.

- **Python Libraries**: Requires Python 3.12+ with standard library xmlrpc.client (no additional dependencies for Odoo connection). Optional: odoo-mcp if available for enhanced integration.

- **Communication Channels**: Assumes WhatsApp and Gmail monitoring mechanisms are available (from previous phases or MCP tools) to detect incoming messages containing invoice requests.

## Out of Scope

- **Odoo Installation/Configuration**: Setting up the Odoo instance, installing modules, and configuring accounting settings is a user responsibility, not part of this feature.

- **Multi-line Invoices**: Invoices with multiple line items (itemized billing) are not automatically created; users manually add additional lines in Odoo.

- **Multi-currency Support**: Invoices in currencies other than USD require manual creation or enhancement in future phases.

- **Tax Calculation**: Automatic tax calculation and application to invoices is not included; users rely on Odoo's default tax settings or manual entry.

- **Recurring Invoices**: Subscription-based or recurring invoice generation is out of scope; each invoice is created from a distinct invoice request message.

- **Invoice Templates**: Custom invoice layouts, branding, or templates are configured directly in Odoo, not managed by this integration.

- **Payment Gateway Integration**: Processing online payments (credit card, PayPal, etc.) is handled by Odoo's payment modules, not this feature. This feature only records payments already received.

- **Client Onboarding**: Creating new client records (res.partner) in Odoo is out of scope; the system assumes clients already exist or users create them manually.

- **Advanced Odoo Features**: Features like credit notes, refunds, multi-company accounting, and advanced reporting are not automated by this integration.

## Security & Privacy Considerations

- **Credential Storage**: Odoo credentials (ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD) MUST be stored in .env file at project root, never in vault or version control. .env MUST be listed in .gitignore.

- **API Authentication**: System MUST authenticate to Odoo on every session using credentials from .env, storing the session UID only in memory, never persisted to disk.

- **Data Transmission**: All communication with Odoo instance MUST occur over HTTPS (or HTTP for localhost-only deployments where network is trusted). API requests MUST NOT log sensitive data (passwords, full API responses with client details).

- **Client Data Privacy**: Client names, amounts, and invoice details stored in Bank_Transactions.md and approval request files are considered sensitive business data. Files MUST NOT be synced to untrusted cloud storage without encryption.

- **Access Control**: Odoo user account used for API access SHOULD have minimal necessary permissions (invoice and payment CRUD only), not full administrative access.

- **Error Messages**: Error notifications in /Needs_Action/ MUST NOT expose sensitive credentials or internal Odoo database structure. Error messages should be actionable but sanitized (e.g., "Authentication failed - check ODOO_USER and ODOO_PASSWORD in .env" not "Login failed for user 'admin' with password 'secret123'").

- **Audit Trail**: All Odoo API operations MUST be logged to /Logs/odoo-integration.log with timestamps, operation types, and success/failure status for security auditing and troubleshooting.

- **Local-First Compliance**: Odoo instance MUST be self-hosted locally (not cloud-hosted SaaS) to maintain local-first data sovereignty principle. Users MAY host Odoo on local network but SHOULD NOT expose it to public internet without proper security hardening.
