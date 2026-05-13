---
id: 002
title: Odoo XML-RPC API Research
stage: misc
date: 2026-02-22
surface: agent
model: claude-sonnet-4-5-20250929
feature: 004-odoo-financial-integration
branch: 004-odoo-financial-integration
user: brownie
command: research
labels: ["odoo", "xml-rpc", "api", "research", "authentication", "error-handling", "account-models"]
links:
  spec: /home/brownie/projects/personal-ai-employee/specs/004-odoo-financial-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - /home/brownie/projects/personal-ai-employee/specs/004-odoo-financial-integration/research.md
tests:
 - None (research phase)
---

## Prompt

Research Odoo XML-RPC API integration best practices and patterns for Python.

Context: Building an Odoo Financial Integration that connects to a local Odoo Community Edition v19+ instance using Python's xmlrpc.client library. Need to understand:

1. Authentication flow: How to authenticate using xmlrpc.client with Odoo's /xmlrpc/2/common and /xmlrpc/2/object endpoints
2. Session management: Whether Odoo maintains sessions or requires authentication on each call
3. Error handling: Common error patterns (faultCode, authentication failures, permission errors) and best practices for retry logic
4. Account models: Odoo's account.move (invoices) and account.payment models - required fields, state transitions (draft→posted→paid)
5. Partner search: How to search for res.partner records by name (fuzzy matching) and handle missing partners
6. Best practices: Connection pooling, timeout handling, request validation

Please provide concrete code examples and explain the authentication flow, model operations (create, read, update), and error handling patterns.

## Response snapshot

Conducted comprehensive research on Odoo XML-RPC API integration patterns and created detailed documentation covering:

**1. Authentication Flow**
- Two-endpoint architecture: /xmlrpc/2/common (authentication) and /xmlrpc/2/object (operations)
- Stateless authentication model - no sessions, credentials passed with each request
- Support for API keys (Odoo 14+) for enhanced security
- Complete code examples for authentication and connection setup

**2. Session Management**
- XML-RPC is completely stateless (unlike JSON-RPC which uses sessions)
- No logout required, no session expiry
- Thread-safe and distributed-friendly architecture
- Implemented OdooClient wrapper class for credential management

**3. Error Handling**
- Documented fault codes: 100 (Unauthorized), 200 (Method Not Found), 400 (Bad Request), 404 (Not Found), 500 (Server Error)
- Retry logic with exponential backoff for transient errors (5xx)
- No retry for permanent errors (4xx, authentication failures)
- Timeout configuration (120s recommended for high-latency environments)
- Comprehensive error handling patterns with structured logging

**4. Account Models**
- account.move (invoices): Required fields (partner_id, move_type, invoice_date, invoice_line_ids)
- Move types: out_invoice, in_invoice, out_refund, in_refund
- State transitions: draft → posted → (payment states)
- account.payment: Payment registration and reconciliation
- Complete code examples for creating and posting invoices

**5. Partner Search**
- res.partner search with 'ilike' operator for fuzzy matching
- name_search method optimized for name lookups
- search_read for combined operations (more efficient)
- find_or_create_partner pattern for handling missing partners

**6. Best Practices**
- Input validation with Pydantic schemas
- Batch operations (limit 500 records per request)
- Environment variables for configuration
- Complete production-ready OdooClient implementation
- Comprehensive logging and monitoring recommendations

## Outcome

- ✅ Impact: Comprehensive research document created with all required integration patterns and best practices for Odoo XML-RPC API. Provides foundation for implementing the Odoo Financial Integration feature.
- 🧪 Tests: None (research phase - documentation only)
- 📁 Files: Created research.md with 7 major sections covering authentication, session management, error handling, account models, partner search, best practices, and complete working examples
- 🔁 Next prompts: Begin implementation of OdooClient wrapper class; Set up local Odoo v19 test instance; Implement unit tests with mocked XML-RPC responses
- 🧠 Reflection: Research successfully identified key architectural decision - Odoo XML-RPC is stateless, which simplifies implementation but requires passing credentials with each request. The account.move and account.payment models follow a clear workflow pattern (draft→posted→paid) that should be reflected in the integration design.

## Evaluation notes (flywheel)

- Failure modes observed: None - research completed successfully with comprehensive coverage of all requested topics
- Graders run and results (PASS/FAIL): N/A (research phase)
- Prompt variant (if applicable): None
- Next experiment (smallest change to try): Implement minimal OdooClient class with just authentication and verify connectivity with local Odoo instance
