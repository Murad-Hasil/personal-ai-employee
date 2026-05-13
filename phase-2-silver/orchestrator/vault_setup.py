"""vault_setup.py — Idempotent Phase 2 vault initialization.

Creates 9 canonical folders and 3 seed documents if absent.
Run: uv run python -c "from orchestrator.vault_setup import run; run()"
"""
import os
from pathlib import Path

from dotenv import load_dotenv

CANONICAL_FOLDERS = [
    "Inbox", "Needs_Action", "Plans", "Approved", "Rejected",
    "Done", "Logs", "Accounting", "Briefings",
]

DASHBOARD_MD = """\
# AI Employee Dashboard

**Updated**: (not yet run)

## Status

| Metric | Count |
|--------|-------|
| Pending Tasks | 0 |
| Pending Approvals | 0 |
| Completed | 0 |

## Recent Activity

- None

## Failures

- None
"""

COMPANY_HANDBOOK_MD = """\
# Company Handbook

## File Processing Rules

1. All incoming files are processed in FIFO order from /Needs_Action.
2. Sensitive actions (email sends, payments) require human approval via /Approved.
3. Plans are generated for every task before any action is taken.
4. Rejected actions are archived in /Rejected and never retried automatically.
5. All activity is logged to /Logs/loop.log and /Logs/gmail-watcher.log.
"""

BUSINESS_GOALS_MD = """\
# Business Goals

## Strategic Objectives

1. Respond to important emails within 24 hours.
2. Maintain a zero-missed-email rate for Important-labelled Gmail messages.
3. Keep the human owner informed of all AI actions via Dashboard.md.
"""


def run() -> None:
    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")
    vault_path_str = os.environ.get("VAULT_PATH", "").strip()
    if not vault_path_str:
        raise EnvironmentError("VAULT_PATH is not set. Copy .env.example to .env.")
    vault = Path(vault_path_str)
    os.makedirs(vault, exist_ok=True)
    for folder in CANONICAL_FOLDERS:
        os.makedirs(vault / folder, exist_ok=True)
    seed_docs = {
        "Dashboard.md": DASHBOARD_MD,
        "Company_Handbook.md": COMPANY_HANDBOOK_MD,
        "Business_Goals.md": BUSINESS_GOALS_MD,
    }
    for name, content in seed_docs.items():
        doc = vault / name
        if not doc.exists():
            doc.write_text(content, encoding="utf-8")
    print(f"[INFO] vault_setup | Vault initialized at {vault}")


if __name__ == "__main__":
    run()
