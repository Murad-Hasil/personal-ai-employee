#!/usr/bin/env python3
"""
Update Dashboard with Real-Time Odoo Financial Data

Updates AI_Employee_Vault/Dashboard.md with:
- Aged Receivables (unpaid invoices grouped by due date)
- Cash on Hand (from Odoo bank accounts)
- Invoice Statistics (draft, posted, paid)

Called periodically by watchdog or manually triggered.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from orchestrator.odoo_client import OdooClient

logger = logging.getLogger(__name__)


def get_aged_receivables(client: OdooClient) -> Dict[str, float]:
    """
    Get aged receivables from Odoo (unpaid invoice totals).

    Returns:
        dict: {
            'current': float,      # 0-30 days overdue
            'overdue_30': float,   # 30-60 days overdue
            'overdue_60': float,   # 60-90 days overdue
            'overdue_90': float,   # 90+ days overdue
            'total': float         # Total unpaid
        }
    """
    try:
        # Search for posted invoices with outstanding balance
        invoice_ids = client.execute(
            'account.move',
            'search',
            [
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'posted'),
                ('payment_state', 'in', ['not_paid', 'partial'])
            ]
        )

        if not invoice_ids:
            return {
                'current': 0.0,
                'overdue_30': 0.0,
                'overdue_60': 0.0,
                'overdue_90': 0.0,
                'total': 0.0
            }

        # Read invoice details
        invoices = client.execute(
            'account.move',
            'read',
            invoice_ids,
            ['invoice_date_due', 'amount_residual']
        )

        today = datetime.now().date()
        aged = {
            'current': 0.0,
            'overdue_30': 0.0,
            'overdue_60': 0.0,
            'overdue_90': 0.0,
            'total': 0.0
        }

        for inv in invoices:
            amount = inv['amount_residual']
            aged['total'] += amount

            due_date_str = inv.get('invoice_date_due')
            if not due_date_str:
                aged['current'] += amount
                continue

            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
            days_overdue = (today - due_date).days

            if days_overdue < 0:
                aged['current'] += amount
            elif days_overdue < 30:
                aged['current'] += amount
            elif days_overdue < 60:
                aged['overdue_30'] += amount
            elif days_overdue < 90:
                aged['overdue_60'] += amount
            else:
                aged['overdue_90'] += amount

        return aged

    except Exception as e:
        logger.error(f"Failed to get aged receivables: {e}")
        return {
            'current': 0.0,
            'overdue_30': 0.0,
            'overdue_60': 0.0,
            'overdue_90': 0.0,
            'total': 0.0,
            'error': str(e)
        }


def get_cash_on_hand(client: OdooClient) -> float:
    """
    Get cash on hand from Odoo bank accounts.

    Returns:
        float: Total balance across all bank accounts
    """
    try:
        # Search for bank accounts
        journal_ids = client.execute(
            'account.journal',
            'search',
            [('type', '=', 'bank')]
        )

        if not journal_ids:
            return 0.0

        # Read account balances
        journals = client.execute(
            'account.journal',
            'read',
            journal_ids,
            ['name', 'default_account_id']
        )

        total_balance = 0.0

        for journal in journals:
            account_id = journal.get('default_account_id')
            if not account_id:
                continue

            # Read account balance
            # In Odoo, account.account has balance field
            account_id_int = account_id[0] if isinstance(account_id, list) else account_id

            account = client.execute(
                'account.account',
                'read',
                [account_id_int],
                ['current_balance']
            )

            if account:
                balance = account[0].get('current_balance', 0.0)
                total_balance += balance

        return total_balance

    except Exception as e:
        logger.error(f"Failed to get cash on hand: {e}")
        return 0.0


def get_invoice_statistics(client: OdooClient) -> Dict[str, int]:
    """
    Get invoice statistics from Odoo.

    Returns:
        dict: {
            'draft': int,
            'posted': int,
            'paid': int,
            'cancelled': int,
            'total': int
        }
    """
    try:
        stats = {
            'draft': 0,
            'posted': 0,
            'paid': 0,
            'cancelled': 0,
            'total': 0
        }

        # Count draft invoices
        stats['draft'] = client.execute(
            'account.move',
            'search_count',
            [
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'draft')
            ]
        )

        # Count posted (unpaid/partial) invoices
        stats['posted'] = client.execute(
            'account.move',
            'search_count',
            [
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'posted'),
                ('payment_state', 'in', ['not_paid', 'partial'])
            ]
        )

        # Count paid invoices
        stats['paid'] = client.execute(
            'account.move',
            'search_count',
            [
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'posted'),
                ('payment_state', '=', 'paid')
            ]
        )

        # Count cancelled invoices
        stats['cancelled'] = client.execute(
            'account.move',
            'search_count',
            [
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'cancel')
            ]
        )

        stats['total'] = sum([stats['draft'], stats['posted'], stats['paid'], stats['cancelled']])

        return stats

    except Exception as e:
        logger.error(f"Failed to get invoice statistics: {e}")
        return {
            'draft': 0,
            'posted': 0,
            'paid': 0,
            'cancelled': 0,
            'total': 0,
            'error': str(e)
        }


def update_dashboard(vault_path: str = None) -> bool:
    """
    Update Dashboard.md with live Odoo financial data.

    Args:
        vault_path: Path to AI_Employee_Vault (optional)

    Returns:
        bool: True if update successful, False otherwise
    """
    if vault_path is None:
        vault_path = Path.cwd() / "AI_Employee_Vault"
    else:
        vault_path = Path(vault_path)

    dashboard_file = vault_path / "Dashboard.md"

    if not dashboard_file.exists():
        logger.error(f"Dashboard.md not found at {dashboard_file}")
        return False

    try:
        # Connect to Odoo
        client = OdooClient()
        client.authenticate()

        # Fetch financial data
        logger.info("Fetching aged receivables...")
        aged_receivables = get_aged_receivables(client)

        logger.info("Fetching cash on hand...")
        cash_on_hand = get_cash_on_hand(client)

        logger.info("Fetching invoice statistics...")
        invoice_stats = get_invoice_statistics(client)

        # Read current dashboard
        current_content = dashboard_file.read_text(encoding='utf-8')

        # Generate financial snapshot section
        now = datetime.utcnow()
        timestamp = now.strftime("%Y-%m-%d %H:%M UTC")

        financial_section = f"""
## 💰 Financial Snapshot (Live from Odoo)

**Last Updated**: {timestamp}

### Aged Receivables (Unpaid Invoices)

| Category | Amount |
|----------|--------|
| Current (0-30 days) | ${aged_receivables['current']:,.2f} |
| Overdue 30-60 days | ${aged_receivables['overdue_30']:,.2f} |
| Overdue 60-90 days | ${aged_receivables['overdue_60']:,.2f} |
| Overdue 90+ days | ${aged_receivables['overdue_90']:,.2f} |
| **Total Unpaid** | **${aged_receivables['total']:,.2f}** |

### Cash on Hand

| Account | Balance |
|---------|---------|
| **Bank Accounts** | **${cash_on_hand:,.2f}** |

### Invoice Summary

| Status | Count |
|--------|-------|
| Draft | {invoice_stats['draft']} |
| Posted (Unpaid) | {invoice_stats['posted']} |
| Paid | {invoice_stats['paid']} |
| Cancelled | {invoice_stats['cancelled']} |
| **Total** | **{invoice_stats['total']}** |

---
"""

        # Replace or append financial section
        if "## 💰 Financial Snapshot" in current_content:
            # Replace existing section
            import re
            pattern = r'## 💰 Financial Snapshot.*?(?=\n##|\Z)'
            updated_content = re.sub(pattern, financial_section.strip(), current_content, flags=re.DOTALL)
        else:
            # Append to end
            updated_content = current_content.strip() + "\n\n" + financial_section

        # Update timestamp in header
        updated_content = updated_content.replace(
            "**Last Updated**: {{auto-filled by orchestrator}}",
            f"**Last Updated**: {timestamp}"
        )

        # Write updated dashboard
        dashboard_file.write_text(updated_content, encoding='utf-8')

        logger.info(f"✓ Dashboard updated successfully at {timestamp}")
        logger.info(f"  - Total Unpaid: ${aged_receivables['total']:,.2f}")
        logger.info(f"  - Cash on Hand: ${cash_on_hand:,.2f}")
        logger.info(f"  - Total Invoices: {invoice_stats['total']}")

        return True

    except Exception as e:
        logger.error(f"Failed to update dashboard: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Run dashboard update
    success = update_dashboard()

    if success:
        print("✓ Dashboard updated successfully")
        sys.exit(0)
    else:
        print("✗ Dashboard update failed")
        sys.exit(1)
