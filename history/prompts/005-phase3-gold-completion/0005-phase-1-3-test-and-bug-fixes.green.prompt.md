---
id: "0005"
title: Phase 1-3 Test and Bug Fixes
stage: green
date: 2026-03-11
surface: agent
model: claude-sonnet-4-6
feature: 005-phase3-gold-completion
branch: 005-phase3-gold-completion
user: Murad Hasil
command: /sp.phr
labels: ["testing", "bug-fix", "extraction", "phase-3-gold", "invoice-workflow", "regex"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - phase-3-gold/skills/extract_invoice_helpers.py
  - phase-3-gold/skills/extract_invoice_details.py
  - phase-3-gold/watchers/invoice_watcher_helpers.py
tests:
  - phase-3-gold/tests/test_invoice_workflow.py (all tests pass)
---

## Prompt

Mai chahta hon tum phase 1 se phase 3 tak pora app test kar ke check karo isme kya working kar raha ha our kya fix karna ha.

## Response snapshot

Full Phase 1→3 test run kiya. Phase 1 aur Phase 2 sab OK tha. Phase 3 mein 4 missing dependencies install kiye (pandas, psutil, python-frontmatter, python-dateutil) aur 5 bugs fix kiye: (1) `price` keyword missing invoice detection mein, (2) `$2,500` comma se description galat parse ho raha tha, (3) `sender_info` mein `name:` field support nahi tha, (4) `Client:` label case-insensitive nahi tha, (5) `"Due date: April 15th"` pattern match nahi hota tha. Baad mein sab unit tests pass.

## Outcome

- ✅ Impact: Phase 1 aur Phase 2 sab deps OK. Phase 3 mein 4 missing deps install kiye + 5 regex/parsing bugs fix kiye. Full invoice extraction pipeline ab high confidence ke saath correctly extract karta hai: client name, amount, due date, description, sender email/name.
- 🧪 Tests: test_invoice_workflow.py — 0 failures (prev: 1 failure in invoice detection, plus description bug)
- 📁 Files: extract_invoice_helpers.py, extract_invoice_details.py, invoice_watcher_helpers.py
- 🔁 Next prompts: Live E2E test with real Odoo credentials (T028). Fill `.env` and run watchdog_loop.
- 🧠 Reflection: Regex stop-chars (commas in `[^,.]`) are subtle bugs — "$2,500" breaks description extraction at comma. Always test with comma-formatted amounts.

## Evaluation notes (flywheel)

- Failure modes observed: `extract_description` pattern stopped at comma in "$2,500"; `extract_client_name` matched "from:" in YAML before "Client:" in body; `extract_sender_info` had no `name:` field pattern; `is_invoice_request` missing "price" keyword; `extract_due_date` pattern didn't handle "Due date: " label prefix.
- Graders run and results (PASS/FAIL): test_invoice_workflow.py — PASS (all 7 detection + 5 amount + 4 date + 4 slug tests)
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Run live E2E with Odoo — drop file into /Needs_Action/ and verify Pending_Approval file created within 30s.
