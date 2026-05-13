"""Revenue calculation and dashboard update module."""
import logging
import re
from datetime import date, datetime
from typing import Dict, List, Optional
from .vault import Vault
from .audit_logger import AuditLogger
from .utils import (
    format_currency,
    calculate_pro_rata_status,
)

logger = logging.getLogger(__name__)


def calculate_revenue_status(
    goals: Dict,
    transactions: List[Dict],
    current_date: Optional[date] = None
) -> Dict:
    """
    Calculate quarterly and annual revenue status.

    Returns:
        dict with quarterly_status, annual_status, each containing:
            - actual_revenue
            - target_revenue
            - status (on-track/at-risk/behind)
            - actual_pct
            - expected_pct
    """
    if current_date is None:
        current_date = date.today()

    # Extract targets
    quarterly_target = float(goals.get("quarterly_target", 0))
    annual_target = float(goals.get("annual_target", 0))
    fiscal_year = int(goals.get("fiscal_year", current_date.year))
    current_quarter = goals.get("current_quarter", "")

    # Parse current quarter (e.g., "Q1 2026")
    try:
        quarter_num = int(current_quarter.split()[0][1])  # Extract "1" from "Q1"
    except (IndexError, ValueError):
        quarter_num = (current_date.month - 1) // 3 + 1

    # Calculate quarter boundaries
    quarter_start_month = (quarter_num - 1) * 3 + 1
    quarter_start = date(fiscal_year, quarter_start_month, 1)

    if quarter_num < 4:
        quarter_end_month = quarter_start_month + 2
        # Last day of quarter_end_month
        if quarter_end_month in [1, 3, 5, 7, 8, 10, 12]:
            quarter_end = date(fiscal_year, quarter_end_month, 31)
        elif quarter_end_month in [4, 6, 9, 11]:
            quarter_end = date(fiscal_year, quarter_end_month, 30)
        else:  # February
            if fiscal_year % 4 == 0 and (fiscal_year % 100 != 0 or fiscal_year % 400 == 0):
                quarter_end = date(fiscal_year, quarter_end_month, 29)
            else:
                quarter_end = date(fiscal_year, quarter_end_month, 28)
    else:
        quarter_end = date(fiscal_year, 12, 31)

    # Annual boundaries
    annual_start = date(fiscal_year, 1, 1)
    annual_end = date(fiscal_year, 12, 31)

    # Calculate revenue YTD and QTD
    quarterly_revenue = 0.0
    annual_revenue = 0.0

    for txn in transactions:
        try:
            amount_str = txn.get("Amount", "0")
            category = txn.get("Category", "").lower()
            date_str = txn.get("Date", "")

            # Parse amount
            amount = float(amount_str.replace(',', ''))

            # Parse date
            txn_date = datetime.strptime(date_str, "%Y-%m-%d").date()

            # Only count revenue (positive amounts)
            if category == "revenue" and amount > 0:
                # Check if in current quarter
                if quarter_start <= txn_date <= quarter_end:
                    quarterly_revenue += amount

                # Check if in current year
                if annual_start <= txn_date <= annual_end:
                    annual_revenue += amount

        except (ValueError, KeyError) as e:
            logger.warning(f"Skipping transaction due to parse error: {e}")
            continue

    # Calculate quarterly status
    q_status, q_actual_pct, q_expected_pct = calculate_pro_rata_status(
        quarterly_revenue,
        quarterly_target,
        quarter_start,
        quarter_end,
        current_date
    )

    # Calculate annual status
    a_status, a_actual_pct, a_expected_pct = calculate_pro_rata_status(
        annual_revenue,
        annual_target,
        annual_start,
        annual_end,
        current_date
    )

    return {
        "quarterly_status": {
            "actual_revenue": quarterly_revenue,
            "target_revenue": quarterly_target,
            "status": q_status,
            "actual_pct": round(q_actual_pct, 1),
            "expected_pct": round(q_expected_pct, 1),
            "period": current_quarter,
            "start_date": quarter_start.isoformat(),
            "end_date": quarter_end.isoformat()
        },
        "annual_status": {
            "actual_revenue": annual_revenue,
            "target_revenue": annual_target,
            "status": a_status,
            "actual_pct": round(a_actual_pct, 1),
            "expected_pct": round(a_expected_pct, 1),
            "period": f"{fiscal_year} Annual",
            "start_date": annual_start.isoformat(),
            "end_date": annual_end.isoformat()
        }
    }


def update_dashboard_revenue(vault: Vault, goals: Dict, transactions: List[Dict]) -> None:
    """
    Update Dashboard.md with quarterly and annual revenue progress.

    Appends or updates a "Revenue Tracking" section in the dashboard.
    """
    status = calculate_revenue_status(goals, transactions)

    q_status = status["quarterly_status"]
    a_status = status["annual_status"]

    currency = goals.get("currency", "USD")

    # Format status indicators
    status_icons = {
        "on-track": "✅",
        "at-risk": "⚠️",
        "behind": "🚨",
        "pending": "⏳",
        "overdue": "📅"
    }

    q_icon = status_icons.get(q_status["status"], "❓")
    a_icon = status_icons.get(a_status["status"], "❓")

    # Build revenue section
    revenue_section = f"""
## 📊 Revenue Tracking

**Last Updated**: {datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}

### {q_status["period"]} Revenue

| Metric | Value |
|--------|-------|
| **Actual Revenue** | {format_currency(q_status["actual_revenue"], currency)} |
| **Target Revenue** | {format_currency(q_status["target_revenue"], currency)} |
| **Progress** | {q_status["actual_revenue"] / q_status["target_revenue"] * 100 if q_status["target_revenue"] > 0 else 0:.1f}% of target |
| **Status** | {q_icon} **{q_status["status"].upper()}** |
| **Expected Progress** | {q_status["expected_pct"]}% (based on time elapsed) |
| **Variance** | {q_status["actual_pct"] - q_status["expected_pct"]:+.1f}% |

### {a_status["period"]} Revenue

| Metric | Value |
|--------|-------|
| **Actual Revenue** | {format_currency(a_status["actual_revenue"], currency)} |
| **Target Revenue** | {format_currency(a_status["target_revenue"], currency)} |
| **Progress** | {a_status["actual_revenue"] / a_status["target_revenue"] * 100 if a_status["target_revenue"] > 0 else 0:.1f}% of target |
| **Status** | {a_icon} **{a_status["status"].upper()}** |
| **Expected Progress** | {a_status["expected_pct"]}% (based on time elapsed) |
| **Variance** | {a_status["actual_pct"] - a_status["expected_pct"]:+.1f}% |

---
"""

    # Read existing dashboard
    dashboard_content = vault.read_file("Dashboard.md")

    # Check if revenue section exists
    if "## 📊 Revenue Tracking" in dashboard_content:
        # Replace existing section
        # Find start and end of section
        pattern = r"## 📊 Revenue Tracking.*?(?=\n##|\Z)"
        dashboard_content = re.sub(pattern, revenue_section.strip(), dashboard_content, flags=re.DOTALL)
    else:
        # Append new section
        dashboard_content += "\n" + revenue_section

    # Write updated dashboard
    vault.write_file("Dashboard.md", dashboard_content)

    # Audit log dashboard update
    audit = AuditLogger(vault.vault_path)
    audit.log(
        action="update_dashboard",
        target="Dashboard.md",
        outcome="success",
        metadata={
            "quarterly_revenue": q_status["actual_revenue"],
            "quarterly_target": q_status["target_revenue"],
            "quarterly_status": q_status["status"],
            "annual_revenue": a_status["actual_revenue"],
            "annual_target": a_status["target_revenue"],
            "annual_status": a_status["status"]
        }
    )

    logger.info(f"Updated Dashboard.md: Q{q_status['period']} {q_status['status']}, Annual {a_status['status']}")
