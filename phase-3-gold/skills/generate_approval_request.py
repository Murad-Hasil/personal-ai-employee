"""
Generate Approval Request Skill

Creates HITL approval files in /Pending_Approval with full FR-007 YAML front-matter.

Author: AI Employee (Phase 3 Gold)
"""

import re
import os
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def generate_approval_request(
    invoice_result: Dict[str, Any],
    original_message: str,
    sender_info: Optional[Dict[str, str]] = None,
    vault_path: Optional[str] = None,
) -> str:
    """
    Write an INVOICE_REQUEST_*.md file to /Pending_Approval/.

    invoice_result must include all FR-007 fields (merged by InvoiceRequestHandler):
        odoo_invoice_id, odoo_invoice_url, client_name, amount, currency,
        description, due_date, source_channel, request_date, needs_review.

    Returns:
        Absolute path to created file.

    Raises:
        IOError: If file write fails.
    """
    if vault_path is None:
        vault_path = os.getenv(
            "VAULT_PATH",
            "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault",
        )

    pending_dir = Path(vault_path) / "Pending_Approval"
    pending_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    client_slug = slugify(invoice_result.get('client_name') or invoice_result.get('partner_name') or 'Unknown')
    filepath = pending_dir / f"INVOICE_REQUEST_{ts}_{client_slug}.md"

    needs_review: List[str] = invoice_result.get('needs_review', [])
    needs_review_yaml = "\n".join(f"  - \"{r}\"" for r in needs_review) if needs_review else "  []"

    yaml_fm = f"""---
type: invoice_approval
odoo_invoice_id: {invoice_result.get('odoo_invoice_id')}
odoo_invoice_url: {invoice_result.get('odoo_invoice_url')}
client_name: {invoice_result.get('client_name') or invoice_result.get('partner_name', 'Unknown')}
amount: {invoice_result.get('amount') or invoice_result.get('amount_total', 0)}
currency: {invoice_result.get('currency', 'USD')}
description: {invoice_result.get('description', '')}
due_date: {invoice_result.get('due_date', '')}
source_channel: {invoice_result.get('source_channel', 'needs_action_file')}
request_date: {invoice_result.get('request_date', datetime.utcnow().isoformat() + 'Z')}
approval_status: pending
needs_review:
{needs_review_yaml}
invoice_number: {invoice_result.get('invoice_number', '')}
partner_id: {invoice_result.get('partner_id', '')}
partner_name: {invoice_result.get('partner_name', '')}
---"""

    body = f"""
# Invoice Approval Request

## Invoice Details

**Client**: {invoice_result.get('client_name') or invoice_result.get('partner_name', 'Unknown')}
**Amount**: ${invoice_result.get('amount') or invoice_result.get('amount_total', 0):.2f} {invoice_result.get('currency', 'USD')}
**Description**: {invoice_result.get('description', 'N/A')}
**Due Date**: {invoice_result.get('due_date', 'N/A')}
**Odoo Link**: {invoice_result.get('odoo_invoice_url', 'N/A')}

{_format_review_flags(needs_review)}

## Original Request

```
{original_message[:500]}
```

## Actions

**To APPROVE**: Move this file to `/Approved/`
**To REJECT**: Rename with `REJECT_` prefix and move to `/Needs_Action/`

---
*Processed by AI Employee (v0.1) - Verified by Human | Auto-generated {datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}*
"""

    try:
        filepath.write_text(yaml_fm + "\n" + body, encoding='utf-8')
        logger.info(f"Approval request created: {filepath.name}")
        return str(filepath)
    except Exception as e:
        raise IOError(f"Failed to write approval request: {e}") from e


def _format_review_flags(flags: List[str]) -> str:
    if not flags:
        return ""
    items = "\n".join(f"- ⚠️ {f}" for f in flags)
    return f"\n**Review Required**:\n{items}\n"


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r'\s+', '-', text)
    text = re.sub(r'[^a-z0-9-]', '', text)
    text = re.sub(r'-+', '-', text)
    return text.strip('-')[:50]
