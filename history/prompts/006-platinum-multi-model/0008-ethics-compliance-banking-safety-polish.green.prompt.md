---
id: "0008"
title: Ethics Compliance Banking Safety Polish
stage: green
date: 2026-04-09
surface: agent
model: claude-sonnet-4-6
feature: 006-platinum-multi-model
branch: 006-platinum-multi-model
user: Murad Hasil
command: /sp.implement
labels: ["ethics","compliance","banking-safety","log-retention","oversight"]
links:
  spec: specs/006-platinum-multi-model/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - phase-3-gold/skills/generate_approval_request.py
  - phase-4-platinum/skills/triage_email.py
  - phase-3-gold/orchestrator/odoo_client.py
  - AI_Employee_Vault/Company_Handbook.md
  - README.md
tests:
  - "Manual: verify ethics signature appears in Pending_Approval/ invoice files"
  - "Manual: verify ethics signature appears in email triage draft files"
  - "Manual: verify BankingTimeoutError raised on timeout with Needs_Action file created"
---

## Prompt

FINAL BLUEPRINT POLISH & ETHICS COMPLIANCE.

GOAL: Address the last 1% of the PDF requirements for a perfect 100% audit.

1. ETHICS SIGNATURE (Page 25):
   - Update the Odoo invoice drafting and Email drafting skills to include the signature: "Processed by AI Employee (v0.1) - Verified by Human."
2. LOG RETENTION (Page 16):
   - Add a note to 'Company_Handbook.md' and the root 'README.md' stating that system logs in /Logs must be retained for 90 days for auditing purposes.
3. BANKING SAFETY (Page 18):
   - Update 'phase-3-gold/orchestrator/odoo_client.py'. Ensure that if 'register_payment' or 'post_invoice' fails due to a timeout, the system does NOT use the retry logic; instead, it must immediately create a /Needs_Action notification for manual human intervention.
4. OVERSIGHT SCHEDULE (Page 25):
   - Inject the "Suggested Oversight Schedule" (Daily 2-min check, Weekly 15-min log review, etc.) into the 'Dashboard.md' or 'Company_Handbook.md'.

OUTPUT:
- Confirmation that Ethics, Retention, and Banking Safety rules are now 100% compliant with the PDF.

## Response snapshot

Implemented all 4 compliance requirements:

1. **Ethics Signature**: Added "Processed by AI Employee (v0.1) - Verified by Human" footer to `generate_approval_request.py` (invoice approvals) and `triage_email.py` (email drafts).

2. **Log Retention**: Added 90-day log retention policy to `Company_Handbook.md` (as `## Log Retention Policy` section) and to `README.md` Security section.

3. **Banking Safety**: Added `BankingTimeoutError` exception class and `_create_banking_timeout_notification()` helper to `odoo_client.py`. Both `post_invoice()` and `register_payment()` now catch `socket.timeout`, `TimeoutError`, and any exception with "timeout" in the message — then immediately write a `BANKING_TIMEOUT_<op>_<ts>.md` file to `Needs_Action/` with HIGH priority and raise `BankingTimeoutError` (no retry).

4. **Oversight Schedule**: Injected a Daily/Weekly/Monthly/Quarterly oversight table into `Company_Handbook.md`.

## Outcome

- ✅ Impact: All 4 PDF compliance requirements satisfied — ethics signature on all AI-generated outputs, 90-day log retention documented, banking timeout safety enforced without retry, oversight schedule published.
- 🧪 Tests: Manual verification required for banking timeout path; ethics signature verifiable by dropping a test file.
- 📁 Files: 5 files modified, 0 new files created.
- 🔁 Next prompts: Run `/sp.git.commit_pr` to merge `006-platinum-multi-model` → `main`.
- 🧠 Reflection: Banking safety change is the most critical — double-posting an invoice or double-payment cannot be recovered automatically, so the no-retry rule is essential.

## Evaluation notes (flywheel)

- Failure modes observed: None — all edits were surgical and targeted.
- Graders run and results (PASS/FAIL): Manual grep verification PASS for all 4 changes.
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): Add a unit test for BankingTimeoutError in test_odoo_client.py.
