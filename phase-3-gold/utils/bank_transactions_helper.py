"""
Bank Transactions Helper

Utilities for reading and updating Bank_Transactions.md with Odoo sync status.
Handles markdown table parsing, YAML frontmatter updates, and transaction matching.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import re
import os
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


def parse_bank_transactions(vault_path: Optional[str] = None) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Parse Bank_Transactions.md into frontmatter and transaction list.

    Args:
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)

    Returns:
        tuple: (frontmatter_dict, transactions_list)
            frontmatter_dict: {last_sync, transaction_count, total_revenue_ytd, total_expenses_ytd}
            transactions_list: [{transaction_id, date, amount, category, description,
                                  synced_to_odoo, odoo_entry_id, sync_error}, ...]

    Raises:
        FileNotFoundError: If Bank_Transactions.md doesn't exist
        ValueError: If parsing fails
    """
    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault")

    bank_file = Path(vault_path) / "Bank_Transactions.md"

    if not bank_file.exists():
        raise FileNotFoundError(f"Bank_Transactions.md not found at {bank_file}")

    try:
        with open(bank_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse YAML frontmatter
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not frontmatter_match:
            raise ValueError("Missing YAML frontmatter in Bank_Transactions.md")

        frontmatter_text = frontmatter_match.group(1)
        frontmatter = {}
        for line in frontmatter_text.strip().split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip().strip('"')
                # Convert numeric values
                if key in ['transaction_count']:
                    frontmatter[key] = int(value)
                elif key in ['total_revenue_ytd', 'total_expenses_ytd']:
                    frontmatter[key] = float(value)
                else:
                    frontmatter[key] = value

        # Parse transaction table
        transactions = []
        table_match = re.search(r'\| Transaction ID.*?\n\|---.*?\n(.*?)(?:\n\n|\Z)', content, re.DOTALL)
        if not table_match:
            logger.warning("No transaction table found in Bank_Transactions.md")
            return frontmatter, []

        table_rows = table_match.group(1).strip().split('\n')
        for row in table_rows:
            if not row.strip() or not row.startswith('|'):
                continue

            cells = [cell.strip() for cell in row.split('|')[1:-1]]  # Remove empty first/last
            if len(cells) >= 8:
                transaction = {
                    'transaction_id': cells[0],
                    'date': cells[1],
                    'amount': float(cells[2]) if cells[2] else 0.0,
                    'category': cells[3],
                    'description': cells[4],
                    'synced_to_odoo': cells[5].lower() == 'true',
                    'odoo_entry_id': int(cells[6]) if cells[6].strip() else None,
                    'sync_error': cells[7] if cells[7].strip() else None
                }
                transactions.append(transaction)

        logger.info(f"Parsed {len(transactions)} transactions from Bank_Transactions.md")
        return frontmatter, transactions

    except Exception as e:
        logger.error(f"Failed to parse Bank_Transactions.md: {e}", exc_info=True)
        raise ValueError(f"Failed to parse Bank_Transactions.md: {e}")


def update_transaction_sync_status(
    transaction_id: str,
    odoo_entry_id: int,
    success: bool = True,
    error_message: Optional[str] = None,
    vault_path: Optional[str] = None
) -> None:
    """
    Update sync status for a specific transaction in Bank_Transactions.md.

    Args:
        transaction_id: Transaction ID to update (e.g., "TXN-001")
        odoo_entry_id: Odoo account.move ID (for invoices) or account.payment ID (for payments)
        success: Whether sync succeeded
        error_message: Error message if sync failed
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)

    Raises:
        FileNotFoundError: If Bank_Transactions.md doesn't exist
        ValueError: If transaction_id not found
    """
    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault")

    bank_file = Path(vault_path) / "Bank_Transactions.md"

    if not bank_file.exists():
        raise FileNotFoundError(f"Bank_Transactions.md not found at {bank_file}")

    try:
        with open(bank_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find transaction row
        pattern = rf'\| {re.escape(transaction_id)}\s+\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|'
        match = re.search(pattern, content)
        if not match:
            raise ValueError(f"Transaction {transaction_id} not found in Bank_Transactions.md")

        old_row = match.group(0)

        # Parse existing row
        cells = [cell.strip() for cell in old_row.split('|')[1:-1]]

        # Update cells
        cells[5] = 'true' if success else 'false'  # Synced to Odoo
        cells[6] = str(odoo_entry_id) if success else ''  # Odoo Entry ID
        cells[7] = error_message if error_message else ''  # Sync Error

        # Rebuild row
        new_row = '| ' + ' | '.join(cells) + ' |'

        # Replace in content
        new_content = content.replace(old_row, new_row)

        # Update frontmatter last_sync timestamp
        new_content = re.sub(
            r'last_sync:\s*"[^"]*"',
            f'last_sync: "{datetime.utcnow().isoformat()}Z"',
            new_content
        )

        # Write updated content
        with open(bank_file, 'w', encoding='utf-8') as f:
            f.write(new_content)

        logger.info(f"Updated sync status for {transaction_id}: success={success}, odoo_id={odoo_entry_id}")

    except Exception as e:
        logger.error(f"Failed to update transaction sync status: {e}", exc_info=True)
        raise


def find_unsynced_transactions(vault_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get all transactions that haven't been synced to Odoo.

    Args:
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)

    Returns:
        list: List of unsynced transaction dicts

    Raises:
        FileNotFoundError: If Bank_Transactions.md doesn't exist
        ValueError: If parsing fails
    """
    _, transactions = parse_bank_transactions(vault_path)
    unsynced = [txn for txn in transactions if not txn['synced_to_odoo']]
    logger.info(f"Found {len(unsynced)} unsynced transactions")
    return unsynced


def add_transaction_row(
    transaction_id: str,
    date: str,
    amount: float,
    category: str,
    description: str,
    vault_path: Optional[str] = None
) -> None:
    """
    Add a new transaction row to Bank_Transactions.md.

    Args:
        transaction_id: Unique transaction ID (e.g., "TXN-005")
        date: ISO 8601 date (YYYY-MM-DD)
        amount: Amount (positive for revenue, negative for expenses)
        category: "revenue" or "expense"
        description: Human-readable description
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)

    Raises:
        FileNotFoundError: If Bank_Transactions.md doesn't exist
        ValueError: If transaction_id already exists or invalid category
    """
    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault")

    if category not in ['revenue', 'expense']:
        raise ValueError(f"Invalid category: {category}. Must be 'revenue' or 'expense'")

    bank_file = Path(vault_path) / "Bank_Transactions.md"

    if not bank_file.exists():
        raise FileNotFoundError(f"Bank_Transactions.md not found at {bank_file}")

    try:
        with open(bank_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check for duplicate transaction_id
        if f"| {transaction_id}" in content:
            raise ValueError(f"Transaction {transaction_id} already exists")

        # Find table end (before "## Notes" section)
        table_end_match = re.search(r'(\| TXN-.*?\|.*?\n)(\n## Notes)', content, re.DOTALL)
        if not table_end_match:
            raise ValueError("Could not find transaction table end")

        # Build new row
        new_row = f"| {transaction_id} | {date} | {amount:.2f} | {category} | {description} | false | | |\n"

        # Insert new row before "## Notes"
        insertion_point = table_end_match.end(1)
        new_content = content[:insertion_point] + new_row + content[insertion_point:]

        # Update frontmatter transaction_count
        current_count_match = re.search(r'transaction_count:\s*(\d+)', new_content)
        if current_count_match:
            current_count = int(current_count_match.group(1))
            new_content = re.sub(
                r'transaction_count:\s*\d+',
                f'transaction_count: {current_count + 1}',
                new_content
            )

        # Update YTD totals
        frontmatter, transactions = parse_bank_transactions(vault_path)

        # Recalculate totals including new transaction
        total_revenue = sum(txn['amount'] for txn in transactions if txn['category'] == 'revenue' and txn['amount'] > 0)
        total_expenses = abs(sum(txn['amount'] for txn in transactions if txn['category'] == 'expense' and txn['amount'] < 0))

        # Add new transaction to totals
        if category == 'revenue' and amount > 0:
            total_revenue += amount
        elif category == 'expense' and amount < 0:
            total_expenses += abs(amount)

        new_content = re.sub(
            r'total_revenue_ytd:\s*[\d.]+',
            f'total_revenue_ytd: {total_revenue:.2f}',
            new_content
        )
        new_content = re.sub(
            r'total_expenses_ytd:\s*[\d.]+',
            f'total_expenses_ytd: {total_expenses:.2f}',
            new_content
        )

        # Write updated content
        with open(bank_file, 'w', encoding='utf-8') as f:
            f.write(new_content)

        logger.info(f"Added transaction {transaction_id} to Bank_Transactions.md")

    except Exception as e:
        logger.error(f"Failed to add transaction row: {e}", exc_info=True)
        raise
