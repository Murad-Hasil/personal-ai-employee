"""
Fetch Financial Health (Phase 7)

Queries Odoo for open/unpaid invoices and updates the
<!-- FINANCIAL_HEALTH_START/END --> section in Dashboard.md.

Author: AI Employee (Phase 3 Gold)
"""

import os
import re
import logging
import tempfile
from datetime import date, datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_START = "<!-- FINANCIAL_HEALTH_START -->"
_END = "<!-- FINANCIAL_HEALTH_END -->"
_DOMAIN = [
    ('state', '=', 'posted'),
    ('move_type', '=', 'out_invoice'),
    ('payment_state', 'in', ['not_paid', 'in_payment']),
]
_FIELDS = ['name', 'partner_id', 'amount_residual', 'invoice_date_due', 'currency_id']


def query_open_invoices(odoo_client) -> list[dict]:
    """Fetch all open/unpaid customer invoices from Odoo."""
    results = odoo_client.execute(
        'account.move', 'search_read', [_DOMAIN], {'fields': _FIELDS}
    )
    logger.info(f"Odoo returned {len(results)} open invoices")
    return results


def aggregate_health(invoices: list[dict]) -> dict:
    """Compute financial health metrics from invoice list."""
    today = date.today().isoformat()
    total_unpaid = sum(inv.get('amount_residual', 0) for inv in invoices)
    overdue = sorted(
        [
            inv for inv in invoices
            if inv.get('invoice_date_due') and inv['invoice_date_due'] < today
        ],
        key=lambda x: x['invoice_date_due'],
    )[:5]

    overdue_list = []
    for inv in overdue:
        partner = inv.get('partner_id', [None, 'Unknown'])
        due = inv['invoice_date_due']
        days = (date.today() - date.fromisoformat(due)).days
        overdue_list.append({
            'name': partner[1] if isinstance(partner, list) else str(partner),
            'amount': inv.get('amount_residual', 0),
            'due': due,
            'days_overdue': days,
        })

    return {
        'total_unpaid': total_unpaid,
        'open_invoices': len(invoices),
        'overdue_clients': overdue_list,
        'last_updated': datetime.now().isoformat(timespec='seconds'),
    }


def _render_section(health: dict) -> str:
    """Render markdown for the FINANCIAL_HEALTH section."""
    lines = [
        f"**Last Updated**: {health['last_updated']}  ",
        f"**Total Unpaid**: ${health['total_unpaid']:,.2f}  ",
        f"**Open Invoices**: {health['open_invoices']}  ",
        "",
    ]
    if health['overdue_clients']:
        lines += [
            "### Overdue Clients",
            "",
            "| Client | Amount | Due Date | Days Overdue |",
            "|--------|--------|----------|-------------|",
        ]
        for c in health['overdue_clients']:
            lines.append(
                f"| {c['name']} | ${c['amount']:,.2f} | {c['due']} | {c['days_overdue']} |"
            )
    return "\n".join(lines) + "\n"


def update_dashboard_section(health: dict, vault_path: Path) -> None:
    """Atomically replace the FINANCIAL_HEALTH section in Dashboard.md."""
    dashboard = vault_path / "Dashboard.md"
    if not dashboard.exists():
        logger.warning("Dashboard.md not found — skipping update")
        return

    content = dashboard.read_text(encoding='utf-8')
    section = f"{_START}\n{_render_section(health)}{_END}"

    if _START in content and _END in content:
        # Replace existing section
        content = re.sub(
            re.escape(_START) + r'.*?' + re.escape(_END),
            section,
            content,
            flags=re.DOTALL,
        )
    else:
        # Append section if markers absent
        content += f"\n\n## Financial Health\n\n{section}\n"

    # Atomic write: temp file then replace
    tmp = dashboard.with_suffix('.tmp')
    tmp.write_text(content, encoding='utf-8')
    tmp.replace(dashboard)
    logger.info("Dashboard.md financial health section updated")


def _write_offline_notification(vault_path: Path, error: str) -> None:
    """Create ODOO_OFFLINE_HEALTH_*.md in /Needs_Action/ without touching Dashboard.md."""
    needs_action = vault_path / "Needs_Action"
    needs_action.mkdir(parents=True, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    (needs_action / f"ODOO_OFFLINE_HEALTH_{ts}.md").write_text(
        f"---\ntype: odoo_offline\ntimestamp: {datetime.utcnow().isoformat()}Z\n---\n\n"
        f"# Financial Health Fetch Failed\n\n**Error**: {error}\n\n"
        "Dashboard.md has NOT been modified (stale data preserved).\n",
        encoding='utf-8',
    )


def fetch_financial_health(vault_path: Optional[Path] = None) -> bool:
    """
    Fetch Odoo open invoices and update Dashboard.md.

    Returns True on success, False if Odoo is unreachable.
    Dashboard.md is never modified on failure.
    """
    if vault_path is None:
        vault_path = Path(os.getenv(
            "VAULT_PATH",
            "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault",
        ))

    from orchestrator.odoo_client import OdooClient
    try:
        odoo_client = OdooClient()
        odoo_client.authenticate()
        invoices = query_open_invoices(odoo_client)
        health = aggregate_health(invoices)
        update_dashboard_section(health, vault_path)
        logger.info(
            f"Financial health update complete: "
            f"${health['total_unpaid']:,.2f} unpaid across {health['open_invoices']} invoices"
        )
        return True
    except Exception as e:
        logger.error(f"Financial health fetch failed: {e}")
        _write_offline_notification(vault_path, str(e))
        return False
