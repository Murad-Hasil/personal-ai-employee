"""
Extract Invoice Details Skill

Parses natural language messages to extract invoice information.
Falls back to manual review flags when extraction is incomplete.

Author: AI Employee (Phase 3 Gold)
"""

import re
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from skills.extract_invoice_helpers import (
    extract_amount,
    extract_description,
    extract_due_date,
)

logger = logging.getLogger(__name__)


def extract_invoice_details(
    message_content: str,
    sender_info: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Extract invoice details from natural language message.

    Returns:
        dict with keys: client_name, amount, currency, description,
        due_date, extraction_confidence, needs_review
    """
    logger.info("Extracting invoice details from message")
    needs_review: List[str] = []

    amount = extract_amount(message_content)
    if amount is None:
        needs_review.append("[NEEDS REVIEW: missing amount]")
        logger.warning("Could not extract amount")

    description = extract_description(message_content)
    if not description:
        needs_review.append("[NEEDS REVIEW: missing description]")
        description = "Consulting Services"

    due_date = extract_due_date(message_content)
    if not due_date:
        due_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        needs_review.append("[NEEDS REVIEW: missing due date]")

    client_name = extract_client_name(message_content, sender_info)
    if not client_name:
        needs_review.append("[NEEDS REVIEW: missing client name]")
        logger.warning("Could not extract client name")

    confidence = 'high' if not needs_review else 'low'
    result = {
        'client_name': client_name,
        'amount': amount,
        'currency': 'USD',
        'description': description,
        'due_date': due_date,
        'extraction_confidence': confidence,
        'needs_review': needs_review,
    }
    logger.info(f"Extraction complete: confidence={confidence}, flags={needs_review}")
    return result


def extract_client_name(
    text: str,
    sender_info: Optional[Dict[str, str]] = None,
) -> Optional[str]:
    """
    Extract client name from text or sender info.

    Priority:
    1. Natural-language "invoice/bill/send invoice to [Name] for" patterns
    2. Explicit label patterns ("client: Name")
    3. sender_info['name'] fallback
    """
    # Priority 1: action-verb patterns (FR-002 core requirement)
    action_patterns = [
        r"(?:please\s+)?invoice\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for",
        r"bill\s+(?:to\s+)?([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for",
        r"send\s+(?:an?\s+)?invoice\s+to\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)",
        r"charge\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)\s+for",
    ]
    for pattern in action_patterns:
        match = re.search(pattern, text)
        if match:
            name = match.group(1).strip()
            if 2 <= len(name) <= 60:
                return name

    # Priority 2: explicit label patterns — client/customer/company first, then from
    for label_pattern in [
        r'(?:client|customer|company):\s*([A-Za-z][a-zA-Z &.]*)',
        r'from:\s*([A-Za-z][a-zA-Z ]*)',  # from: without @ (not email)
    ]:
        match = re.search(label_pattern, text, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            if 2 <= len(name) <= 60 and '@' not in name:
                return name

    # Priority 3: sender_info fallback
    if sender_info and sender_info.get('name'):
        return sender_info['name']

    return None


def is_invoice_request(text: str) -> bool:
    """Return True if text contains invoice request keywords."""
    keywords = [
        'invoice', 'bill', 'send invoice', 'create invoice',
        'payment link', 'quote', 'estimate', 'charge', 'price',
    ]
    text_lower = text.lower()
    return any(kw in text_lower for kw in keywords)
