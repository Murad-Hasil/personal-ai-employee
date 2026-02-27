#!/usr/bin/env python3
"""
Bank Transactions Updater - Update Bank_Transactions.md with Invoice Confirmations

Updates the Bank_Transactions.md file with invoice confirmation status,
invoice numbers, and timestamps. Uses file locking to prevent concurrent
modification conflicts.
"""

import os
import fcntl
import re
import yaml
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class BankTransactionsError(Exception):
    """Base exception for bank transactions operations"""
    pass


def find_transaction_by_invoice_id(
    transactions_file: str | Path,
    odoo_invoice_id: int
) -> Optional[int]:
    """
    Parse Bank_Transactions.md, locate row with matching odoo_invoice_id.

    T083: Implement find_transaction_by_invoice_id() - parse Bank_Transactions.md
          markdown table, locate row with matching odoo_invoice_id

    Args:
        transactions_file: Path to Bank_Transactions.md
        odoo_invoice_id: Odoo invoice ID to search for

    Returns:
        Row index (0-based, excluding header rows) or None if not found
    """
    transactions_file = Path(transactions_file)

    if not transactions_file.exists():
        logger.warning(f"Bank transactions file not found: {transactions_file}")
        return None

    try:
        with open(transactions_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split into front-matter and body
        parts = content.split('---', 2)
        if len(parts) < 3:
            logger.warning("Bank_Transactions.md missing YAML front-matter")
            return None

        body = parts[2]

        # Find table rows (format: | ... | odoo_invoice_id | ...)
        # We'll look for the Odoo Entry ID column
        lines = body.split('\n')
        table_started = False
        row_index = -2  # Start at -2 because header and separator don't count

        for line in lines:
            line = line.strip()

            # Detect table start
            if line.startswith('|') and 'Transaction ID' in line:
                table_started = True
                continue

            if table_started and line.startswith('|'):
                # Skip separator line
                if re.match(r'^\|[\s\-|]+\|$', line):
                    continue

                row_index += 1

                # Parse columns
                columns = [col.strip() for col in line.split('|')]

                # Find Odoo Entry ID column (usually column index 6)
                # Format: | TXN-ID | Date | Amount | Category | Description | Synced | Odoo Entry ID | Error |
                if len(columns) >= 8:
                    odoo_entry_col = columns[6]  # Odoo Entry ID column
                    if odoo_entry_col.strip():
                        try:
                            entry_id = int(odoo_entry_col.strip())
                            if entry_id == odoo_invoice_id:
                                logger.debug(f"Found transaction for invoice #{odoo_invoice_id} at row {row_index}")
                                return row_index
                        except ValueError:
                            continue

        logger.debug(f"No transaction found for invoice #{odoo_invoice_id}")
        return None

    except Exception as e:
        logger.error(f"Error searching Bank_Transactions.md: {e}")
        return None


def update_transaction_with_confirmation(
    transactions_file: str | Path,
    odoo_invoice_id: int,
    invoice_number: str,
    confirmation_timestamp: str,
    vault_root: Optional[str] = None
) -> bool:
    """
    Update Bank_Transactions.md with invoice confirmation details.

    Combines T082-T087 into a single high-level operation.

    T084: Update transaction status from 'pending_approval' to 'invoiced'
    T085: Add confirmation timestamp
    T086: Preserve YAML front-matter and table formatting
    T087: Use file locking to prevent concurrent modifications

    Args:
        transactions_file: Path to Bank_Transactions.md
        odoo_invoice_id: Odoo invoice ID
        invoice_number: Final invoice number (e.g., "INV/2026/0002")
        confirmation_timestamp: ISO timestamp of confirmation
        vault_root: Vault root directory (optional)

    Returns:
        True if update successful, False otherwise

    Raises:
        BankTransactionsError: If update fails
    """
    if vault_root is None:
        vault_root = os.path.join(os.getcwd(), "AI_Employee_Vault")

    transactions_file = Path(vault_root) / "Bank_Transactions.md"

    if not transactions_file.exists():
        logger.warning(f"Bank_Transactions.md not found at {transactions_file}")
        return False

    try:
        # T087: Use file locking
        with open(transactions_file, 'r+', encoding='utf-8') as f:
            # Acquire exclusive lock
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)

            try:
                # Read current content
                content = f.read()

                # Parse YAML front-matter
                parts = content.split('---', 2)
                if len(parts) < 3:
                    raise BankTransactionsError("Invalid Bank_Transactions.md format")

                yaml_content = parts[1].strip()
                body = parts[2]

                # T086: Preserve YAML front-matter
                metadata = yaml.safe_load(yaml_content)

                # Update last_sync timestamp
                metadata['last_sync'] = datetime.utcnow().isoformat() + "Z"

                # Process table rows
                lines = body.split('\n')
                updated_lines = []
                table_started = False
                row_index = -2
                updated = False

                for line in lines:
                    # Detect table
                    if '| Transaction ID |' in line:
                        table_started = True
                        updated_lines.append(line)
                        continue

                    if table_started and line.strip().startswith('|'):
                        # Skip separator
                        if re.match(r'^\|[\s\-|]+\|$', line):
                            updated_lines.append(line)
                            continue

                        row_index += 1
                        columns = [col.strip() for col in line.split('|')]

                        # Check if this row has our invoice ID
                        if len(columns) >= 8:
                            odoo_entry_col = columns[6]
                            if odoo_entry_col.strip():
                                try:
                                    entry_id = int(odoo_entry_col.strip())
                                    if entry_id == odoo_invoice_id:
                                        # T084: Update status to 'invoiced'
                                        # T085: Add confirmation timestamp
                                        # Format: | TXN | Date | Amount | Category | Desc | Synced | Odoo ID | Error |
                                        columns[5] = f"true ({confirmation_timestamp})"  # Synced column
                                        columns[6] = f"{odoo_invoice_id} ({invoice_number})"  # Odoo Entry ID
                                        columns[7] = ""  # Clear any error

                                        # Reconstruct row
                                        updated_line = "| " + " | ".join(columns[1:-1]) + " |"
                                        updated_lines.append(updated_line)
                                        updated = True
                                        logger.info(
                                            f"Updated transaction for invoice #{odoo_invoice_id} → {invoice_number}"
                                        )
                                        continue
                                except ValueError:
                                    pass

                    updated_lines.append(line)

                if not updated:
                    logger.warning(f"No transaction found with Odoo invoice ID {odoo_invoice_id}")
                    return False

                # Reconstruct file
                updated_yaml = yaml.dump(metadata, default_flow_style=False, sort_keys=False)
                updated_content = f"""---
{updated_yaml.strip()}
---

{chr(10).join(updated_lines)}
"""

                # Write updated content
                f.seek(0)
                f.write(updated_content)
                f.truncate()
                f.flush()
                os.fsync(f.fileno())

                logger.info(f"Bank_Transactions.md updated successfully for invoice {invoice_number}")
                return True

            finally:
                # T087: Release lock
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    except Exception as e:
        error_msg = f"Failed to update Bank_Transactions.md: {e}"
        logger.error(error_msg)
        raise BankTransactionsError(error_msg) from e


if __name__ == "__main__":
    # Test harness
    import sys

    if len(sys.argv) > 2:
        invoice_id = int(sys.argv[1])
        invoice_num = sys.argv[2]
        timestamp = datetime.utcnow().isoformat() + "Z"

        logging.basicConfig(level=logging.INFO)

        try:
            result = update_transaction_with_confirmation(
                transactions_file="AI_Employee_Vault/Bank_Transactions.md",
                odoo_invoice_id=invoice_id,
                invoice_number=invoice_num,
                confirmation_timestamp=timestamp
            )
            if result:
                print(f"Success! Bank_Transactions.md updated for invoice {invoice_num}")
            else:
                print(f"No transaction found for invoice ID {invoice_id}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        print("Usage: python bank_transactions_updater.py <invoice_id> <invoice_number>")
