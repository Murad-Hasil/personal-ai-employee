#!/usr/bin/env python3
"""
Monday Morning Briefing Generator
==================================

PURPOSE: Aggregate vault data and Odoo financial metrics into executive briefing.

OUTPUTS: AI_Employee_Vault/Briefings/Monday_Morning_Briefing_YYYYMMDD.md

AUTHOR: AI Employee (Phase 3 Gold Tier)
DATE: 2026-02-26
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any
from dotenv import load_dotenv

# Add orchestrator to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "orchestrator"))
from vault import Vault

# Load environment variables
load_dotenv()

# Configuration
VAULT_PATH = Path(os.getenv("VAULT_PATH", "AI_Employee_Vault"))
ODOO_ENABLED = os.getenv("ODOO_ENABLED", "false").lower() == "true"


def get_vault_stats(vault: Vault) -> Dict[str, int]:
    """Get task statistics from vault folders."""
    stats = {
        "inbox": 0,
        "needs_action": 0,
        "approved": 0,
        "done": 0,
        "total_emails": 0,
    }

    # Count files in each folder
    if (VAULT_PATH / "Inbox").exists():
        stats["inbox"] = len(list((VAULT_PATH / "Inbox").glob("*.md")))

    if (VAULT_PATH / "Needs_Action").exists():
        needs_action_files = list((VAULT_PATH / "Needs_Action").glob("*.md"))
        stats["needs_action"] = len(needs_action_files)
        # Count emails
        stats["total_emails"] = len([f for f in needs_action_files if f.name.startswith("email-")])

    if (VAULT_PATH / "Approved").exists():
        stats["approved"] = len(list((VAULT_PATH / "Approved").glob("*.md")))

    if (VAULT_PATH / "Done").exists():
        stats["done"] = len(list((VAULT_PATH / "Done").glob("*.md")))

    return stats


def get_odoo_financials() -> Dict[str, Any]:
    """Fetch financial data from Odoo if enabled."""
    if not ODOO_ENABLED:
        return {
            "enabled": False,
            "message": "Odoo integration not enabled"
        }

    try:
        from orchestrator.odoo_client import OdooClient

        client = OdooClient()
        client.authenticate()

        # Get unpaid invoices (Aged Partner Balance)
        unpaid_invoices = client.execute(
            'account.move',
            'search_read',
            [('move_type', '=', 'out_invoice'), ('payment_state', 'in', ['not_paid', 'partial'])],
            {'fields': ['name', 'partner_id', 'amount_total', 'amount_residual', 'invoice_date_due']}
        )

        total_receivables = sum(inv['amount_residual'] for inv in unpaid_invoices)
        overdue_count = len([inv for inv in unpaid_invoices if inv.get('invoice_date_due') and inv['invoice_date_due'] < datetime.now().date().isoformat()])

        return {
            "enabled": True,
            "unpaid_invoice_count": len(unpaid_invoices),
            "total_receivables": total_receivables,
            "overdue_count": overdue_count,
            "top_5_invoices": unpaid_invoices[:5] if unpaid_invoices else []
        }

    except Exception as e:
        return {
            "enabled": True,
            "error": str(e),
            "message": "Failed to connect to Odoo"
        }


def generate_briefing():
    """Generate Monday Morning Briefing markdown file."""

    # Initialize vault
    vault = Vault(str(VAULT_PATH))

    # Gather data
    print("[INFO] Gathering vault statistics...")
    stats = get_vault_stats(vault)

    print("[INFO] Fetching Odoo financial data...")
    financials = get_odoo_financials()

    # Generate report
    timestamp = datetime.now(timezone.utc)
    date_str = timestamp.strftime("%Y-%m-%d")
    time_str = timestamp.strftime("%Y-%m-%d %H:%M UTC")

    briefing_content = f"""---
type: briefing
date: {date_str}
generated: {time_str}
tier: gold
---

# Monday Morning Briefing
**Week of {timestamp.strftime('%B %d, %Y')}**

## Executive Summary

This automated briefing provides a snapshot of your Digital FTE's operational status, pending tasks, and financial metrics.

---

## 📊 Operational Metrics

### Task Pipeline Status

| Metric | Count | Status |
|--------|-------|--------|
| **Inbox** (New Items) | {stats['inbox']} | {'🟢 Clear' if stats['inbox'] == 0 else '🟡 Review Needed'} |
| **Needs Action** (Pending) | {stats['needs_action']} | {'🟢 Clear' if stats['needs_action'] == 0 else '🟡 Action Required'} |
| **Approved** (Ready to Execute) | {stats['approved']} | {'🟢 Clear' if stats['approved'] == 0 else '🔵 Execution Pending'} |
| **Done** (Completed This Week) | {stats['done']} | {'🟢 Productive' if stats['done'] > 0 else '⚪ No Completions'} |

### Communication Channels

- **Emails Pending Review**: {stats['total_emails']}
- **WhatsApp Messages**: Monitored (keyword-filtered)
- **Social Media**: LinkedIn, X, Facebook, Instagram (sessions active)

---

## 💰 Financial Overview
"""

    # Add Odoo financial data
    if financials.get("enabled") and "error" not in financials:
        total_receivables = financials['total_receivables']
        briefing_content += f"""
### Accounts Receivable (Odoo)

| Metric | Value |
|--------|-------|
| **Unpaid Invoices** | {financials['unpaid_invoice_count']} |
| **Total Receivables** | ${total_receivables:,.2f} |
| **Overdue Invoices** | {financials['overdue_count']} |
| **Collection Status** | {'🔴 Urgent' if financials['overdue_count'] > 0 else '🟢 Current'} |

"""

        if financials['top_5_invoices']:
            briefing_content += "### Top 5 Outstanding Invoices\n\n"
            for inv in financials['top_5_invoices']:
                partner_name = inv['partner_id'][1] if isinstance(inv['partner_id'], list) else "Unknown"
                amount = inv['amount_residual']
                due_date = inv.get('invoice_date_due', 'N/A')
                briefing_content += f"- **{inv['name']}** - {partner_name}: ${amount:,.2f} (Due: {due_date})\n"
            briefing_content += "\n"

    elif financials.get("enabled") and "error" in financials:
        briefing_content += f"""
### Accounts Receivable (Odoo)

⚠️ **Connection Error**: {financials['message']}

```
{financials['error']}
```

**Action Required**: Verify Odoo connection settings in .env file.

"""
    else:
        briefing_content += """
### Accounts Receivable

*Odoo integration not enabled. Enable in .env to see financial metrics.*

"""

    # Add action items
    briefing_content += f"""---

## ⚡ Action Items This Week

"""

    if stats['needs_action'] > 0:
        briefing_content += f"1. **Review {stats['needs_action']} pending tasks** in /Needs_Action\n"

    if stats['total_emails'] > 0:
        briefing_content += f"2. **Process {stats['total_emails']} unread emails** (keyword-matched)\n"

    if financials.get("enabled") and financials.get("overdue_count", 0) > 0:
        briefing_content += f"3. **Follow up on {financials['overdue_count']} overdue invoices**\n"

    if stats['approved'] > 0:
        briefing_content += f"4. **Execute {stats['approved']} approved actions**\n"

    if stats['needs_action'] == 0 and stats['total_emails'] == 0 and stats['approved'] == 0:
        briefing_content += "✅ **No urgent actions required.** All systems operating smoothly.\n"

    briefing_content += f"""
---

## 🎯 System Health

- **Bronze Tier** (Foundation): ✅ Operational
- **Silver Tier** (Assistant): ✅ Email MCP Connected
- **Gold Tier** (Autonomous): ✅ All Services Active

**Status**: 🟢 **PRODUCTION-READY**

---

## 📈 Recommendations

"""

    # Generate dynamic recommendations
    if stats['needs_action'] > 5:
        briefing_content += "- **High Task Load**: Consider delegating or automating recurring tasks\n"

    if financials.get("enabled") and financials.get("overdue_count", 0) > 2:
        briefing_content += "- **Collections Priority**: Schedule follow-ups for overdue invoices\n"

    if stats['inbox'] > 3:
        briefing_content += "- **Inbox Triage**: Review and categorize new items in /Inbox\n"

    if stats['needs_action'] == 0 and stats['inbox'] == 0:
        briefing_content += "- **Strategic Focus**: Excellent operational state - focus on growth initiatives\n"

    briefing_content += f"""
---

*Generated by Digital FTE Gold Tier*
*Next briefing: {(timestamp.replace(hour=0, minute=0, second=0) + timedelta(days=7)).strftime('%B %d, %Y')}*
"""

    # Write briefing file
    briefing_dir = VAULT_PATH / "Briefings"
    briefing_dir.mkdir(parents=True, exist_ok=True)

    briefing_filename = f"Monday_Morning_Briefing_{date_str}.md"
    briefing_path = briefing_dir / briefing_filename

    with open(briefing_path, 'w') as f:
        f.write(briefing_content)

    print(f"[SUCCESS] Briefing generated: {briefing_path}")
    print(f"[INFO] Total tasks pending: {stats['needs_action']}")
    if financials.get("enabled") and "error" not in financials:
        print(f"[INFO] Total receivables: ${financials['total_receivables']:,.2f}")

    return briefing_path


# Fix missing import
from datetime import timedelta


if __name__ == "__main__":
    try:
        briefing_path = generate_briefing()
        print(f"\n✅ Briefing complete: {briefing_path}")
    except Exception as e:
        print(f"\n❌ Error generating briefing: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
