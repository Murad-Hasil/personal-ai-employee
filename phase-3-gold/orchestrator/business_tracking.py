"""Business data loading module for goals and transactions."""
import logging
from datetime import datetime
from typing import Dict, List
from .vault import Vault
from .utils import parse_markdown_table

logger = logging.getLogger(__name__)


def load_business_goals(vault: Vault) -> Dict:
    """
    Load business goals from Business_Goals.md.

    Returns:
        dict with keys: fiscal_year, current_quarter, quarterly_target,
                        annual_target, currency, last_updated
    """
    try:
        metadata, _ = vault.read_with_frontmatter("Business_Goals.md")

        if not metadata:
            logger.warning("Business_Goals.md missing or has no YAML front-matter, using defaults")
            return {
                "fiscal_year": datetime.now().year,
                "current_quarter": f"Q{(datetime.now().month - 1) // 3 + 1} {datetime.now().year}",
                "quarterly_target": 0.0,
                "annual_target": 0.0,
                "currency": "USD",
                "last_updated": datetime.utcnow().isoformat() + "Z"
            }

        return metadata

    except Exception as e:
        logger.error(f"Failed to parse Business_Goals.md: {e}")
        # Return cached or default values
        return {
            "fiscal_year": datetime.now().year,
            "current_quarter": f"Q{(datetime.now().month - 1) // 3 + 1} {datetime.now().year}",
            "quarterly_target": 0.0,
            "annual_target": 0.0,
            "currency": "USD",
            "last_updated": datetime.utcnow().isoformat() + "Z"
        }


def load_transactions(vault: Vault) -> List[Dict]:
    """
    Load and deduplicate transactions from Bank_Transactions.md.

    Returns:
        List of transaction dicts with keys: Date, Description, Amount, Category, transaction_id
    """
    try:
        _, content = vault.read_with_frontmatter("Bank_Transactions.md")
        transactions = parse_markdown_table(content)

        # Deduplicate by transaction_id
        seen_ids = set()
        unique_transactions = []

        for txn in transactions:
            txn_id = txn.get("transaction_id", txn.get("Transaction ID", ""))

            if not txn_id:
                # Generate ID from date + amount + description (first 10 chars)
                date_str = txn.get("Date", "")
                amount_str = str(txn.get("Amount", "0"))
                desc_str = txn.get("Description", "")[:10]
                txn_id = f"{date_str}-{amount_str}-{desc_str}"

            if txn_id in seen_ids:
                logger.warning(f"Duplicate transaction ID: {txn_id}, skipping")
                continue

            seen_ids.add(txn_id)
            unique_transactions.append(txn)

        logger.info(f"Loaded {len(unique_transactions)} unique transactions (filtered {len(transactions) - len(unique_transactions)} duplicates)")

        return unique_transactions

    except Exception as e:
        logger.error(f"Failed to parse Bank_Transactions.md: {e}")
        return []
