"""
Extract Invoice Details Skill

Parses natural language messages to extract invoice information using regex patterns.
Falls back to manual review flags when extraction is incomplete.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import re
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dateutil import parser as date_parser

logger = logging.getLogger(__name__)


def extract_invoice_details(message_content: str, sender_info: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    Extract invoice details from natural language message.

    Args:
        message_content: Message text containing invoice request
        sender_info: Optional dict with sender metadata (email, phone, name)

    Returns:
        dict: {
            'client_name': str | None,
            'amount': float | None,
            'description': str | None,
            'due_date': str | None (ISO 8601),
            'extraction_confidence': 'high' | 'low',
            'needs_review': list[str]
        }
    """
    logger.info("Extracting invoice details from message")
    needs_review = []

    # Extract amount
    amount = extract_amount(message_content)
    if amount is None:
        needs_review.append("missing_amount")
        logger.warning("Could not extract amount from message")

    # Extract description
    description = extract_description(message_content)
    if not description:
        needs_review.append("missing_description")
        description = "Consulting Services"  # Default fallback
        logger.warning(f"Could not extract description, using default: {description}")

    # Extract due date
    due_date = extract_due_date(message_content)
    if not due_date:
        # Default to 30 days from today
        due_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        needs_review.append("missing_due_date")
        logger.warning(f"Could not extract due date, using default: {due_date}")

    # Extract or infer client name
    client_name = extract_client_name(message_content, sender_info)
    if not client_name:
        needs_review.append("missing_client")
        logger.warning("Could not extract client name")

    # Determine extraction confidence
    extraction_confidence = 'high' if len(needs_review) == 0 else 'low'

    result = {
        'client_name': client_name,
        'amount': amount,
        'description': description,
        'due_date': due_date,
        'extraction_confidence': extraction_confidence,
        'needs_review': needs_review
    }

    logger.info(f"Extraction complete: confidence={extraction_confidence}, needs_review={needs_review}")
    return result


def extract_amount(text: str) -> Optional[float]:
    """
    Extract amount from text using regex patterns.

    Patterns supported:
    - $500, $1,200.50
    - 500 USD, 1200.50 USD
    - Amount: $500
    - Price: 1200
    """
    # Pattern 1: $X,XXX.XX format
    pattern1 = r'\$\s*([\d,]+\.?\d*)'
    match = re.search(pattern1, text)
    if match:
        amount_str = match.group(1).replace(',', '')
        return float(amount_str)

    # Pattern 2: XXX USD format
    pattern2 = r'([\d,]+\.?\d*)\s*USD'
    match = re.search(pattern2, text, re.IGNORECASE)
    if match:
        amount_str = match.group(1).replace(',', '')
        return float(amount_str)

    # Pattern 3: Amount: XXX or Price: XXX
    pattern3 = r'(?:amount|price|total|cost):\s*\$?\s*([\d,]+\.?\d*)'
    match = re.search(pattern3, text, re.IGNORECASE)
    if match:
        amount_str = match.group(1).replace(',', '')
        return float(amount_str)

    return None


def extract_description(text: str) -> Optional[str]:
    """
    Extract service/product description from text.

    Patterns supported:
    - "for web development services"
    - "Description: Consulting"
    - "invoice for X" (extracts X)
    """
    # Pattern 1: "for <description>"
    pattern1 = r'(?:invoice|bill|charge|payment)\s+for\s+([^,.!?]+)'
    match = re.search(pattern1, text, re.IGNORECASE)
    if match:
        desc = match.group(1).strip()
        # Limit to first 50 chars for reasonable descriptions
        if len(desc) <= 50:
            return desc

    # Pattern 2: "Description: <description>"
    pattern2 = r'description:\s*([^,.!?\n]+)'
    match = re.search(pattern2, text, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # Pattern 3: Common service keywords
    service_keywords = [
        'consulting', 'development', 'design', 'maintenance', 'support',
        'services', 'project', 'work', 'retainer', 'subscription'
    ]
    for keyword in service_keywords:
        if keyword in text.lower():
            return f"{keyword.capitalize()} Services"

    return None


def extract_due_date(text: str) -> Optional[str]:
    """
    Extract due date from text.

    Patterns supported:
    - "due March 1st", "due Feb 28"
    - "due date: 2026-02-28"
    - "by March 1"
    - Relative: "in 30 days", "within 2 weeks"
    """
    # Pattern 1: "due MONTH DAY" or "by MONTH DAY"
    pattern1 = r'(?:due|by)\s+([A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?)'
    match = re.search(pattern1, text, re.IGNORECASE)
    if match:
        try:
            date_str = match.group(1)
            # Parse with dateutil (handles "March 1st", "Feb 28", etc.)
            parsed_date = date_parser.parse(date_str, fuzzy=True)
            # If year not specified, assume current year or next year if date has passed
            if parsed_date.year == 1900:  # dateutil default year
                parsed_date = parsed_date.replace(year=datetime.now().year)
                if parsed_date < datetime.now():
                    parsed_date = parsed_date.replace(year=datetime.now().year + 1)
            return parsed_date.strftime("%Y-%m-%d")
        except Exception as e:
            logger.debug(f"Failed to parse date '{match.group(1)}': {e}")

    # Pattern 2: ISO date format "2026-02-28"
    pattern2 = r'(\d{4}-\d{2}-\d{2})'
    match = re.search(pattern2, text)
    if match:
        return match.group(1)

    # Pattern 3: Relative dates "in 30 days", "within 2 weeks"
    pattern3 = r'(?:in|within)\s+(\d+)\s+(day|week|month)s?'
    match = re.search(pattern3, text, re.IGNORECASE)
    if match:
        count = int(match.group(1))
        unit = match.group(2).lower()
        if unit == 'day':
            delta = timedelta(days=count)
        elif unit == 'week':
            delta = timedelta(weeks=count)
        elif unit == 'month':
            delta = timedelta(days=count * 30)  # Approximate
        else:
            return None
        due_date = datetime.now() + delta
        return due_date.strftime("%Y-%m-%d")

    return None


def extract_client_name(text: str, sender_info: Optional[Dict[str, str]] = None) -> Optional[str]:
    """
    Extract client name from text or sender info.

    Args:
        text: Message content
        sender_info: Optional dict with 'name', 'email', 'phone'

    Returns:
        str: Client name if found, None otherwise
    """
    # Try sender_info first
    if sender_info and sender_info.get('name'):
        return sender_info['name']

    # Pattern: "from <name>", "client: <name>", "for <name>"
    pattern = r'(?:from|client|customer|for|company):\s*([A-Z][a-zA-Z\s&.]+(?:Corp|Inc|LLC|Ltd)?)'
    match = re.search(pattern, text)
    if match:
        name = match.group(1).strip()
        # Validate name (basic check)
        if 3 <= len(name) <= 50:
            return name

    return None


def is_invoice_request(text: str) -> bool:
    """
    Determine if message contains invoice request keywords.

    Args:
        text: Message content

    Returns:
        bool: True if message appears to be an invoice request
    """
    keywords = [
        'invoice', 'bill', 'send invoice', 'create invoice',
        'payment link', 'price', 'quote', 'estimate', 'charge'
    ]
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in keywords)
