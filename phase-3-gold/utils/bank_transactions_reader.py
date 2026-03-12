"""
Bank Transactions Reader

Read-only utilities for Bank_Transactions.md:
parsing, sync status updates, and unsynced lookups.

Author: AI Employee (Phase 3 Gold)
"""

import re
import os
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


def _resolve_vault(vault_path: Optional[str]) -> Path:
    if vault_path is None:
        vault_path = os.getenv(
            "VAULT_PATH",
            "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault",
        )
    return Path(vault_path)


def parse_bank_transactions(
    vault_path: Optional[str] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Parse Bank_Transactions.md into (frontmatter, transactions).

    Raises:
        FileNotFoundError, ValueError
    """
    bank_file = _resolve_vault(vault_path) / "Accounting" / "Bank_Transactions.md"
    if not bank_file.exists():
        bank_file = _resolve_vault(vault_path) / "Bank_Transactions.md"
    if not bank_file.exists():
        raise FileNotFoundError(f"Bank_Transactions.md not found near {bank_file}")

    with open(bank_file, 'r', encoding='utf-8') as f:
        content = f.read()

    fm_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if not fm_match:
        raise ValueError("Missing YAML frontmatter in Bank_Transactions.md")

    frontmatter: Dict[str, Any] = {}
    for line in fm_match.group(1).strip().split('\n'):
        if ':' in line:
            key, val = line.split(':', 1)
            key, val = key.strip(), val.strip().strip('"')
            if key == 'transaction_count':
                frontmatter[key] = int(val) if val else 0
            elif key in ('total_revenue_ytd', 'total_expenses_ytd'):
                frontmatter[key] = float(val) if val else 0.0
            else:
                frontmatter[key] = val

    transactions: List[Dict[str, Any]] = []
    tbl = re.search(r'\| Transaction ID.*?\n\|---.*?\n(.*?)(?:\n\n|\Z)', content, re.DOTALL)
    if tbl:
        for row in tbl.group(1).strip().split('\n'):
            if not row.strip() or not row.startswith('|'):
                continue
            cells = [c.strip() for c in row.split('|')[1:-1]]
            if len(cells) >= 8:
                transactions.append({
                    'transaction_id': cells[0],
                    'date': cells[1],
                    'amount': float(cells[2]) if cells[2] else 0.0,
                    'category': cells[3],
                    'description': cells[4],
                    'synced_to_odoo': cells[5].lower() == 'true',
                    'odoo_entry_id': int(cells[6]) if cells[6].strip() else None,
                    'sync_error': cells[7] if cells[7].strip() else None,
                })

    logger.info(f"Parsed {len(transactions)} transactions")
    return frontmatter, transactions


def update_transaction_sync_status(
    transaction_id: str,
    odoo_entry_id: int,
    success: bool = True,
    error_message: Optional[str] = None,
    vault_path: Optional[str] = None,
) -> None:
    """Update sync status for a specific transaction."""
    bank_file = _resolve_vault(vault_path) / "Accounting" / "Bank_Transactions.md"
    if not bank_file.exists():
        bank_file = _resolve_vault(vault_path) / "Bank_Transactions.md"

    with open(bank_file, 'r', encoding='utf-8') as f:
        content = f.read()

    pattern = rf'\| {re.escape(transaction_id)}\s+\|.*?\|'
    match = re.search(pattern, content)
    if not match:
        raise ValueError(f"Transaction {transaction_id} not found")

    old_row = match.group(0)
    cells = [c.strip() for c in old_row.split('|')[1:-1]]
    cells[5] = 'true' if success else 'false'
    cells[6] = str(odoo_entry_id) if success else ''
    cells[7] = error_message if error_message else ''
    new_row = '| ' + ' | '.join(cells) + ' |'
    content = content.replace(old_row, new_row)
    content = re.sub(
        r'last_sync:\s*"[^"]*"',
        f'last_sync: "{datetime.utcnow().isoformat()}Z"',
        content,
    )

    with open(bank_file, 'w', encoding='utf-8') as f:
        f.write(content)
    logger.info(f"Updated sync for {transaction_id}: success={success}")


def find_unsynced_transactions(vault_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return transactions with synced_to_odoo=False."""
    _, txns = parse_bank_transactions(vault_path)
    return [t for t in txns if not t['synced_to_odoo']]
