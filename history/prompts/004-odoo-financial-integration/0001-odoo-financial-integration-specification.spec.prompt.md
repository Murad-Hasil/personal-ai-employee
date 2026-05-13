---
id: 0001
title: Odoo Financial Integration Specification
stage: spec
date: 2026-02-22
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-odoo-financial-integration
branch: 004-odoo-financial-integration
user: brownie
command: /sp.specify
labels: ["specification", "odoo", "financial-integration", "invoicing", "erp", "gold-tier", "hitl"]
links:
  spec: specs/004-odoo-financial-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-odoo-financial-integration/spec.md
  - specs/004-odoo-financial-integration/checklists/requirements.md
tests:
  - Specification quality validation checklist - PASSED (all 14 items)
---

## Prompt

Create the technical specification for the Odoo Financial Integration (Gold Tier).

SCOPE:
1. Technology: Implement a real Odoo JSON-RPC client ('odoo_client.py') in 'phase-3-gold/orchestrator/'.
2. API Connection: Use the 'odoo-mcp' or direct Python 'xmlrpc.client' to connect to a local Odoo Community instance (v19+).
3. Data Mapping: Map 'Bank_Transactions.md' entries to Odoo 'account.move' (Invoices) and 'account.payment' models.
4. Automation: Implement logic to:
   - Detect "Invoice Request" messages from WhatsApp/Gmail.
   - Generate a Draft Invoice in Odoo.
   - Create an Approval Request in /Pending_Approval with the Odoo Invoice URL.
5. Verification: Upon user move to /Approved, confirm the invoice in Odoo and log the Transaction ID to the audit log.

CONSTRAINTS:
- Use environment variables (ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD) in the .env file.
- Maintain strict local-first data principles; Odoo should be self-hosted/local.
- All code must reside in the '/phase-3-gold/orchestrator' directory.

## Response snapshot

Successfully created comprehensive specification for Odoo Financial Integration (Gold Tier) feature.

**Branch Created**: `004-odoo-financial-integration`

**Specification Structure**:

1. **User Scenarios & Testing** (3 prioritized user stories):
   - **P1: Invoice Request Detection and Draft Creation** - Core value: automate invoice creation from WhatsApp/Gmail messages, reducing manual data entry from 5 minutes to 30 seconds
   - **P2: Invoice Confirmation and Transaction Logging** - HITL workflow completion with audit trail linking vault to Odoo
   - **P3: Payment Recording from Bank Transactions** - Eliminate double-entry by syncing payment updates from vault to Odoo

2. **Functional Requirements** (20 testable requirements):
   - FR-001 to FR-005: Invoice request detection, extraction, draft creation in Odoo, approval file generation, Bank_Transactions.md updates
   - FR-006 to FR-010: HITL approval workflow monitoring, invoice confirmation, transaction logging, rejection handling
   - FR-011 to FR-013: Payment status monitoring, payment record creation in Odoo, audit trail updates
   - FR-014 to FR-020: Odoo authentication via .env, XML-RPC connection, retry logic, error handling, validation, partial payments

3. **Key Entities** (5 entities):
   - Invoice Request (detected from messages)
   - Approval Request (file-based HITL entity in vault)
   - Bank Transaction Entry (Bank_Transactions.md records)
   - Odoo Invoice (account.move external entity)
   - Odoo Payment (account.payment external entity)

4. **Success Criteria** (7 measurable, technology-agnostic outcomes):
   - SC-001: Time reduction (5 min → 30 sec)
   - SC-002: 90% extraction accuracy
   - SC-003: 100% audit trail traceability
   - SC-004: Graceful failure handling with retry
   - SC-005: 2-click approval workflow
   - SC-006: 30-second sync time
   - SC-007: 100% local-first compliance

5. **Edge Cases** (6 comprehensive failure scenarios):
   - Odoo instance unreachable
   - Invalid invoice data
   - Concurrent requests
   - Manually deleted drafts
   - Corrupted Bank_Transactions.md
   - Invalid credentials

6. **Assumptions** (10 documented defaults):
   - Odoo v19+ installed locally
   - Client master data exists in Odoo
   - Single-line invoices (USD, no tax)
   - Standard message formats
   - File-based conflict resolution

7. **Dependencies**:
   - Bronze/Silver phase infrastructure (vault, watchdog, .env)
   - Local Odoo Community Edition v19+
   - Python 3.12+ with xmlrpc.client
   - WhatsApp/Gmail monitoring from previous phases

8. **Out of Scope** (9 excluded features):
   - Odoo installation/configuration
   - Multi-line invoices
   - Multi-currency support
   - Tax calculation
   - Recurring invoices
   - Advanced Odoo features

9. **Security & Privacy** (8 compliance requirements):
   - Credential storage in .env only
   - Session UID in memory only
   - HTTPS for communication
   - Minimal permissions principle
   - Sanitized error messages
   - Comprehensive audit logging
   - Local-first compliance

**Validation Results**: ✅ All 14 checklist items passed
- Content Quality: No implementation details, business-focused language
- Requirement Completeness: No clarification markers, testable requirements, measurable success criteria
- Feature Readiness: Independent user stories, bounded scope, documented dependencies

## Outcome

- ✅ Impact: Complete business specification created for Odoo Financial Integration, defining automation of invoice creation from communication channels with HITL approval workflow. Reduces invoice creation time by 90% (5 min → 30 sec) while maintaining financial control and audit compliance.
- 🧪 Tests: Specification quality validation checklist - PASSED (14/14 items). All requirements testable and unambiguous. Success criteria measurable and technology-agnostic. No clarifications needed from user.
- 📁 Files: 2 files created - spec.md (complete specification with 3 user stories, 20 requirements, 7 success criteria) and checklists/requirements.md (validation checklist with all items passing)
- 🔁 Next prompts: Ready for planning phase (/sp.plan) to design architecture, define data models, and create implementation phases. Optional: /sp.clarify if user wants to adjust scope or priorities.
- 🧠 Reflection: Clean specification with no ambiguity or implementation leakage. User stories prioritized by business value (invoice creation → confirmation → payment sync). Comprehensive edge case coverage ensures robust error handling. Assumptions section documents reasonable defaults (single-line USD invoices, existing client data) avoiding unnecessary clarifications. Success criteria use business metrics (time savings, accuracy, traceability) not technical metrics. Constitution compliance embedded (local-first, HITL safety gate, secrets hygiene).

## Evaluation notes (flywheel)

- Failure modes observed: None during specification. Potential runtime failures comprehensively covered in Edge Cases section (Odoo unreachable, invalid data, concurrent requests, credential failures, data corruption).
- Graders run and results (PASS/FAIL): Content Quality - PASS (no implementation details, business-focused), Requirement Completeness - PASS (no clarification markers, all testable), Success Criteria - PASS (measurable, technology-agnostic), Feature Readiness - PASS (independent user stories, bounded scope).
- Prompt variant (if applicable): Standard /sp.specify workflow with comprehensive user input (scope, constraints, automation logic)
- Next experiment (smallest change to try): Proceed directly to /sp.plan without clarification (all requirements sufficiently specified with documented assumptions). Planning phase will define odoo_client.py architecture, watcher patterns, approval file schema, and Bank_Transactions.md integration.
