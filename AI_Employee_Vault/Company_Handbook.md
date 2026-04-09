# Company Handbook — Rules of Engagement

## File Naming Conventions

- All files: lowercase, words separated by hyphens (e.g., `invoice-acme-2026.pdf`)
- Task files: descriptive, no spaces (e.g., `review-contract-bigco.md`)
- Dates in filenames: ISO format `YYYYMMDD` (e.g., `report-20260219.md`)

## Folder Routing Rules

| Folder | What goes here |
|--------|---------------|
| /Inbox | Raw inputs not yet reviewed |
| /Needs_Action | Tasks awaiting AI or human processing |
| /Plans | Multi-step plans created by AI Employee |
| /Approved | HITL-approved actions ready to execute |
| /Rejected | Cancelled or rejected actions (kept for audit) |
| /Done | Completed and processed tasks |
| /Logs | System logs (do not edit manually) |
| /Accounting | Financial records and invoices |
| /Briefings | Weekly CEO briefing documents |

## Log Retention Policy

> **Audit Requirement**: All system logs stored in `/Logs` must be retained for a minimum of **90 days** for auditing and compliance purposes. Do not delete log files manually. Automated cleanup must preserve files created within the last 90 days.

## Task Lifecycle

Pending → In_Progress → Done

A task in /Needs_Action/ should not be moved manually unless rejecting it.
The AI Employee handles all lifecycle transitions automatically.

## Suggested Oversight Schedule

| Frequency | Duration | Activity |
|-----------|----------|----------|
| **Daily** | ~2 min | Scan `Pending_Approval/` for new items needing review. Check `Dashboard.md` for any alerts. |
| **Weekly** | ~15 min | Review `Logs/` for errors or warnings. Check `Done/` to confirm completed tasks are correct. |
| **Monthly** | ~30 min | Audit `Logs/` for unusual patterns. Verify no unexpected Odoo invoices were posted. Review AI response quality in `Done/`. |
| **Quarterly** | ~1 hr | Full review of all AI-generated content. Update `Company_Handbook.md` rules if needed. Rotate API keys. |

> Note: Banking operations (`post_invoice`, `register_payment`) that timeout always create a `Needs_Action` file — check daily.
