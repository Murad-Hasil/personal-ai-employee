"""
Odoo Community accounting sync module (Phase 7 optional feature).

This is a mock implementation that demonstrates the architecture for Odoo
integration. Real implementation requires odoo-mcp server configuration.
"""
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime
from .vault import Vault
from .audit_logger import AuditLogger

logger = logging.getLogger(__name__)


def is_odoo_enabled() -> bool:
    """
    Check if Odoo integration is enabled via environment variable.

    Returns:
        True if ODOO_ENABLED=true, False otherwise
    """
    return os.getenv("ODOO_ENABLED", "false").lower() == "true"


def sync_transaction_to_odoo(
    transaction: Dict,
    vault: Vault,
    dry_run: bool = True
) -> Dict:
    """
    Sync a single transaction to Odoo as a journal entry.

    Args:
        transaction: Transaction dict with Date, Description, Amount, Category
        vault: Vault instance
        dry_run: If True, don't actually sync (default for mock)

    Returns:
        dict with outcome, odoo_id (if success), error (if failed)
    """
    audit = AuditLogger(vault.vault_path)

    # Extract transaction fields
    date_str = transaction.get("Date", "")
    description = transaction.get("Description", "")
    amount = float(transaction.get("Amount", "0").replace(',', ''))
    category = transaction.get("Category", "").lower()
    txn_id = transaction.get("transaction_id", "")

    logger.info(f"Syncing transaction {txn_id} to Odoo: {description} (${amount})")

    if dry_run:
        # Mock response
        mock_odoo_id = f"odoo-journal-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        audit.log(
            action="odoo_journal_entry",
            target=txn_id,
            outcome="success (dry-run)",
            metadata={
                "description": description,
                "amount": amount,
                "category": category,
                "odoo_id": mock_odoo_id,
                "dry_run": True
            }
        )

        return {
            "outcome": "success (dry-run)",
            "odoo_id": mock_odoo_id,
            "error": None
        }

    # Real Odoo sync would happen here via MCP server
    # Example (not implemented):
    # try:
    #     odoo_client = get_odoo_mcp_client()
    #     journal_entry = odoo_client.create_journal_entry({
    #         "date": date_str,
    #         "ref": txn_id,
    #         "line_ids": [
    #             {"account_id": get_account_id(category), "debit": amount if amount > 0 else 0, "credit": abs(amount) if amount < 0 else 0},
    #             {"account_id": get_bank_account_id(), "debit": abs(amount) if amount < 0 else 0, "credit": amount if amount > 0 else 0}
    #         ]
    #     })
    #     return {"outcome": "success", "odoo_id": journal_entry["id"], "error": None}
    # except Exception as e:
    #     audit.log(action="odoo_journal_entry", target=txn_id, outcome="failed", error=str(e))
    #     return {"outcome": "failed", "odoo_id": None, "error": str(e)}

    logger.warning("Odoo sync called without dry_run but real implementation not available")
    return {
        "outcome": "failed",
        "odoo_id": None,
        "error": "Odoo MCP server not configured"
    }


def sync_all_unsynced_transactions(vault: Vault, dry_run: bool = True) -> Dict:
    """
    Sync all transactions that haven't been synced to Odoo yet.

    Args:
        vault: Vault instance
        dry_run: If True, don't actually sync (default for mock)

    Returns:
        dict with synced_count, failed_count, errors
    """
    if not is_odoo_enabled():
        logger.info("Odoo sync skipped (ODOO_ENABLED=false)")
        return {"synced_count": 0, "failed_count": 0, "errors": []}

    logger.info("Starting Odoo sync for all unsynced transactions...")

    # Load transactions
    from .business_tracking import load_transactions
    transactions = load_transactions(vault)

    synced_count = 0
    failed_count = 0
    errors = []

    for txn in transactions:
        # Check if already synced (would check YAML front-matter in real implementation)
        odoo_id = txn.get("odoo_id", None)

        if odoo_id:
            logger.debug(f"Transaction {txn.get('transaction_id')} already synced (Odoo ID: {odoo_id})")
            continue

        # Sync transaction
        result = sync_transaction_to_odoo(txn, vault, dry_run=dry_run)

        if "success" in result["outcome"]:
            synced_count += 1
        else:
            failed_count += 1
            errors.append(f"{txn.get('transaction_id')}: {result['error']}")

    logger.info(f"Odoo sync complete: {synced_count} synced, {failed_count} failed")

    return {
        "synced_count": synced_count,
        "failed_count": failed_count,
        "errors": errors
    }
