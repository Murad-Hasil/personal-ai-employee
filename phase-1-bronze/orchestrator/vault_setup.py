"""vault_setup.py — idempotent vault and seed document initializer (Phase 1).

Run once (or many times safely):
    uv run python orchestrator/vault_setup.py
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

CANONICAL_FOLDERS = [
    "Inbox",
    "Needs_Action",
    "Plans",
    "Approved",
    "Rejected",
    "Done",
    "Logs",
    "Accounting",
    "Briefings",
]

DASHBOARD_MD = """\
# AI Employee Dashboard

**Last Updated**: {{auto-filled by orchestrator}}

## Status

| Metric | Value |
|--------|-------|
| Pending Tasks | 0 |
| Completed Tasks | 0 |
| Last Loop Run | Never |
| Last Briefing | Never |

## Bank Balance

> 💰 **Not connected** — update manually or connect accounting integration in Phase 3.

## Pending Messages

> 📬 **Not connected** — Email/LinkedIn integration available in Phase 2.

## Active Projects

> *(Update manually in Business_Goals.md)*
"""

COMPANY_HANDBOOK_MD = """\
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
"""

BUSINESS_GOALS_MD = """\
# Business Goals

## Strategic Objectives

> *(Update this section with your current business goals — the AI Employee reads this for context.)*

- [ ] Goal 1: ...
- [ ] Goal 2: ...
- [ ] Goal 3: ...

## Active Projects

> *(List projects currently in flight)*

- Project A: ...

## Key Metrics to Track

> *(What numbers matter most to you?)*

- Revenue target: ...
- Key clients: ...
"""

SEED_DOCS: dict[str, str] = {
    "Dashboard.md": DASHBOARD_MD,
    "Company_Handbook.md": COMPANY_HANDBOOK_MD,
    "Business_Goals.md": BUSINESS_GOALS_MD,
}


def main() -> None:
    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

    vault_path_str = os.environ.get("VAULT_PATH", "").strip()
    if not vault_path_str:
        print(
            "[ERROR] VAULT_PATH environment variable is not set.\n"
            "Copy phase-1-bronze/.env.example to phase-1-bronze/.env and fill in VAULT_PATH.",
            file=sys.stderr,
        )
        sys.exit(1)

    vault_path = Path(vault_path_str)
    os.makedirs(vault_path, exist_ok=True)

    # Create canonical folders (idempotent)
    for folder in CANONICAL_FOLDERS:
        folder_path = vault_path / folder
        os.makedirs(folder_path, exist_ok=True)
        print(f"[INFO] Creating vault folder: {folder}/         ✓")

    # Create seed documents (never overwrite existing)
    for filename, content in SEED_DOCS.items():
        doc_path = vault_path / filename
        if doc_path.exists():
            print(f"[INFO] {filename} already exists — skipping")
        else:
            doc_path.write_text(content, encoding="utf-8")
            print(f"[INFO] Creating {filename}                 ✓")

    print("[INFO] Vault initialization complete.")


if __name__ == "__main__":
    main()
