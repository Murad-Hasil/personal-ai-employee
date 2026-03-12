"""
Odoo Partner Matching Utilities

Provides fuzzy matching for client names, email, and phone number lookups.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import logging
from typing import Optional, Dict, Any
import re

logger = logging.getLogger(__name__)


def find_partner_by_email(
    odoo_client,
    email: str
) -> Optional[int]:
    """
    Search for res.partner by email address.

    Args:
        odoo_client: OdooClient instance
        email: Email address to search

    Returns:
        int: Partner ID if found, None otherwise

    Raises:
        OdooAPIError: If search fails
    """
    try:
        partner_ids = odoo_client.execute('res.partner', 'search', [['email', '=', email]], limit=1)
        if partner_ids:
            logger.info(f"Found partner by email '{email}': ID {partner_ids[0]}")
            return partner_ids[0]
        return None
    except Exception as e:
        logger.error(f"Error searching partner by email '{email}': {e}")
        raise


def find_partner_by_phone(
    odoo_client,
    phone: str
) -> Optional[int]:
    """
    Search for res.partner by phone or mobile number.

    Args:
        odoo_client: OdooClient instance
        phone: Phone number to search (formats: +1-555-0100, 555-0100, etc.)

    Returns:
        int: Partner ID if found, None otherwise

    Raises:
        OdooAPIError: If search fails
    """
    try:
        # Normalize phone for matching
        normalized_phone = normalize_phone(phone)

        # Search by phone field
        partner_ids = odoo_client.execute('res.partner', 'search', [['phone', 'ilike', phone]], limit=1)
        if partner_ids:
            logger.info(f"Found partner by phone '{phone}': ID {partner_ids[0]}")
            return partner_ids[0]

        # Try mobile field if phone search failed
        partner_ids = odoo_client.execute('res.partner', 'search', [['mobile', 'ilike', phone]], limit=1)
        if partner_ids:
            logger.info(f"Found partner by mobile '{phone}': ID {partner_ids[0]}")
            return partner_ids[0]

        return None
    except Exception as e:
        logger.error(f"Error searching partner by phone '{phone}': {e}")
        raise


def fuzzy_match_partner(
    odoo_client,
    name: str,
    create_if_missing: bool = False,
    additional_data: Optional[Dict[str, Any]] = None
) -> Optional[int]:
    """
    Search for partner by name using fuzzy matching (ilike operator).

    Tries exact match first, then fuzzy match. Optionally creates partner
    if not found.

    Args:
        odoo_client: OdooClient instance
        name: Client name to search (e.g., "Acme Corp")
        create_if_missing: If True, create partner with name if not found
        additional_data: Additional partner data (email, phone) for creation

    Returns:
        int: Partner ID if found/created, None if not found and create_if_missing=False

    Raises:
        OdooAPIError: If search/create fails
    """
    try:
        # Try exact match first
        partner_ids = odoo_client.execute('res.partner', 'search', [['name', '=', name]], limit=1)
        if partner_ids:
            logger.info(f"Found exact match for partner '{name}': ID {partner_ids[0]}")
            return partner_ids[0]

        # Try fuzzy match with ilike (case-insensitive LIKE)
        partner_ids = odoo_client.execute('res.partner', 'search', [['name', 'ilike', name]], limit=1)
        if partner_ids:
            logger.info(f"Found fuzzy match for partner '{name}': ID {partner_ids[0]}")
            return partner_ids[0]

        # Partner not found
        if create_if_missing:
            logger.info(f"Partner '{name}' not found. Creating new partner...")
            partner_data = {'name': name}
            if additional_data:
                # Only include writable fields (customer_rank is computed in Odoo 18)
                allowed = {'email', 'phone', 'mobile', 'street', 'city', 'country_id', 'vat'}
                partner_data.update({k: v for k, v in additional_data.items() if k in allowed})

            partner_id = odoo_client.execute('res.partner', 'create', partner_data)
            logger.info(f"Created new partner '{name}': ID {partner_id}")
            return partner_id
        else:
            logger.warning(f"Partner '{name}' not found and create_if_missing=False")
            return None

    except Exception as e:
        logger.error(f"Error in fuzzy match for partner '{name}': {e}")
        raise


def normalize_phone(phone: str) -> str:
    """
    Normalize phone number for matching.

    Removes common separators (spaces, dashes, parentheses) and
    standardizes format for comparison.

    Args:
        phone: Raw phone number

    Returns:
        str: Normalized phone number (digits only)
    """
    # Remove all non-digit characters
    return re.sub(r'[^\d]', '', phone)


def extract_email_from_message(message_content: str) -> Optional[str]:
    """
    Extract email address from message content using regex.

    Args:
        message_content: Message text

    Returns:
        str: First email address found, None if no email found
    """
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    match = re.search(email_pattern, message_content)
    return match.group(0) if match else None
