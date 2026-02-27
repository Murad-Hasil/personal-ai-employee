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

## Task Lifecycle

Pending → In_Progress → Done

A task in /Needs_Action/ should not be moved manually unless rejecting it.
The AI Employee handles all lifecycle transitions automatically.
