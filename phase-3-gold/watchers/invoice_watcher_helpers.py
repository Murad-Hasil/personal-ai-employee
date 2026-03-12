"""
Invoice Watcher Helpers

Pure-function helpers for the InvoiceRequestWatcher:
sender info extraction and offline notification creation.

Author: AI Employee (Phase 3 Gold)
"""

import re
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


def extract_sender_info(content: str) -> Optional[Dict[str, str]]:
    """
    Extract sender info from YAML front-matter.

    Returns dict with email/phone/name keys, or None if no front-matter.
    """
    fm = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not fm:
        return None

    text = fm.group(1)
    info: Dict[str, str] = {}

    for field, patterns in [
        ('email', [r'sender_email:\s*(.+)', r'email:\s*(.+)', r'from:\s*([\w.+%-]+@[\w.-]+\.\w+)']),
        ('phone', [r'sender_phone:\s*(.+)', r'phone:\s*(.+)']),
    ]:
        for pattern in patterns:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                info[field] = m.group(1).strip().strip('"')
                break

    name_m = (
        re.search(r'sender_name:\s*(.+)', text, re.IGNORECASE)
        or re.search(r'^name:\s*(.+)', text, re.IGNORECASE | re.MULTILINE)
        or re.search(r'from:\s*([^@\n]+)$', text, re.IGNORECASE | re.MULTILINE)
    )
    if name_m:
        info['name'] = name_m.group(1).strip().strip('"')

    return info if info else None


def write_odoo_offline_notification(
    vault_path: str,
    original_filename: str,
    error_message: str,
) -> Path:
    """
    Write an ODOO_OFFLINE_*.md notification to /Needs_Action/.

    The original request file is NOT moved — it stays for retry.

    Returns:
        Path to the created notification file.
    """
    needs_action = Path(vault_path) / "Needs_Action"
    needs_action.mkdir(parents=True, exist_ok=True)

    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    notification_path = needs_action / f"ODOO_OFFLINE_{ts}.md"

    content = f"""---
type: odoo_offline
timestamp: {datetime.utcnow().isoformat()}Z
original_file: {original_filename}
---

# Odoo Unreachable — Invoice Request Queued

The invoice request in `{original_filename}` could not be processed
because Odoo is unreachable. The original file has been preserved.

**Error**: {error_message}

## Remediation Steps

1. Verify Odoo is running at `ODOO_URL` in `.env`.
2. Check network connectivity to the Odoo server.
3. Once Odoo is available, re-drop `{original_filename}` into `/Needs_Action/`.
"""

    notification_path.write_text(content, encoding='utf-8')
    logger.warning(f"Odoo offline — notification written: {notification_path.name}")
    return notification_path
