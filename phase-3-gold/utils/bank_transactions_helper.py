"""
Bank Transactions Helper

Adds new transaction rows to Bank_Transactions.md with
exclusive file locking to prevent concurrent-write corruption.

Author: AI Employee (Phase 3 Gold)
"""

import re
import os
import fcntl
import time
import logging
from typing import Optional
from pathlib import Path

from utils.bank_transactions_reader import parse_bank_transactions

logger = logging.getLogger(__name__)

# Re-export readers so existing callers keep working
from utils.bank_transactions_reader import (  # noqa: F401
    update_transaction_sync_status,
    find_unsynced_transactions,
)


def _resolve_bank_file(vault_path: Optional[str]) -> Path:
    if vault_path is None:
        vault_path = os.getenv(
            "VAULT_PATH",
            "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault",
        )
    p = Path(vault_path)
    accounting = p / "Accounting" / "Bank_Transactions.md"
    if accounting.exists():
        return accounting
    return p / "Bank_Transactions.md"


def _acquire_exclusive_lock(file_obj, timeout: float = 10.0) -> None:
    """
    Acquire exclusive advisory lock on file_obj within timeout seconds.

    Raises:
        TimeoutError: If lock not acquired within timeout.
    """
    deadline = time.monotonic() + timeout
    while True:
        try:
            fcntl.flock(file_obj, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if time.monotonic() > deadline:
                raise TimeoutError(
                    f"Could not lock Bank_Transactions.md within {timeout}s"
                )
            time.sleep(0.1)


def add_transaction_row(
    transaction_id: str,
    date: str,
    amount: float,
    category: str,
    description: str,
    vault_path: Optional[str] = None,
) -> None:
    """
    Append a new transaction row to Bank_Transactions.md.

    Uses fcntl.LOCK_EX for concurrency safety (Linux/WSL).

    Args:
        transaction_id: Unique ID (e.g. "INV-00042")
        date: ISO date YYYY-MM-DD
        amount: Positive for revenue, negative for expenses
        category: "revenue" or "expense"
        description: Human-readable description
        vault_path: Path to AI_Employee_Vault

    Raises:
        FileNotFoundError: Bank_Transactions.md missing
        ValueError: Duplicate ID or invalid category
        TimeoutError: Could not acquire file lock within 10s
    """
    if category not in ('revenue', 'expense'):
        raise ValueError(f"Invalid category: {category}")

    bank_file = _resolve_bank_file(vault_path)
    if not bank_file.exists():
        raise FileNotFoundError(f"Bank_Transactions.md not found at {bank_file}")

    with open(bank_file, 'r+', encoding='utf-8') as f:
        _acquire_exclusive_lock(f)
        try:
            content = f.read()

            if f"| {transaction_id}" in content:
                raise ValueError(f"Transaction {transaction_id} already exists")

            # Insert new row before the first blank line after last table row
            new_row = (
                f"| {transaction_id} | {date} | {amount:.2f} | "
                f"{category} | {description} | true | | |\n"
            )
            tbl_end = re.search(
                r'(\| (?:TXN|INV)-.*?\|.*?\n)(\n|## )', content, re.DOTALL
            )
            if tbl_end:
                pos = tbl_end.end(1)
                content = content[:pos] + new_row + content[pos:]
            else:
                content += "\n" + new_row

            # Update transaction_count
            cm = re.search(r'transaction_count:\s*(\d+)', content)
            if cm:
                content = re.sub(
                    r'transaction_count:\s*\d+',
                    f'transaction_count: {int(cm.group(1)) + 1}',
                    content,
                )

            f.seek(0)
            f.write(content)
            f.truncate()
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)

    logger.info(f"Added transaction {transaction_id} to Bank_Transactions.md")
