"""
Extract Invoice Helpers

Pure-function helpers for parsing amounts, descriptions, and dates
from natural language invoice request messages.

Author: AI Employee (Phase 3 Gold)
"""

import re
import logging
from typing import Optional
from datetime import datetime, timedelta
from dateutil import parser as date_parser

logger = logging.getLogger(__name__)


def extract_amount(text: str) -> Optional[float]:
    """
    Extract monetary amount from text.

    Patterns: $500, $1,200.50, 500 USD, Amount: $500
    """
    pattern1 = r'\$\s*([\d,]+\.?\d*)'
    match = re.search(pattern1, text)
    if match:
        return float(match.group(1).replace(',', ''))

    pattern2 = r'([\d,]+\.?\d*)\s*USD'
    match = re.search(pattern2, text, re.IGNORECASE)
    if match:
        return float(match.group(1).replace(',', ''))

    pattern3 = r'(?:amount|price|total|cost):\s*\$?\s*([\d,]+\.?\d*)'
    match = re.search(pattern3, text, re.IGNORECASE)
    if match:
        return float(match.group(1).replace(',', ''))

    return None


def extract_description(text: str) -> Optional[str]:
    """
    Extract service description from text.

    Patterns: "for web development", "Description: Consulting"
    """
    # Pattern 1a: "invoice for $amount for description" — skip currency prefix
    pattern1a = r'(?:invoice|bill|charge|payment)\s+for\s+\$[\d,]+\.?\d*\s+for\s+([^,.!?\n]+)'
    match = re.search(pattern1a, text, re.IGNORECASE)
    if match:
        desc = match.group(1).strip()
        if 3 <= len(desc) <= 100:
            return desc

    # Pattern 1b: "invoice for description" (no currency prefix)
    pattern1b = r'(?:invoice|bill|charge|payment)\s+for\s+([^$\d][^,.!?\n]{2,})'
    match = re.search(pattern1b, text, re.IGNORECASE)
    if match:
        desc = match.group(1).strip()
        if len(desc) <= 100:
            return desc

    pattern2 = r'description:\s*([^,.!?\n]+)'
    match = re.search(pattern2, text, re.IGNORECASE)
    if match:
        return match.group(1).strip()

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

    Patterns: "due March 1st", ISO dates, relative "in 30 days"
    """
    # Pattern 1: "due April 15th", "due date: April 15th", "by March 1"
    pattern1 = r'(?:due\s*(?:date)?[:\s]+|by\s+)([A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?)'
    match = re.search(pattern1, text, re.IGNORECASE)
    if match:
        try:
            parsed = date_parser.parse(match.group(1), fuzzy=True)
            if parsed.year == 1900:
                parsed = parsed.replace(year=datetime.now().year)
                if parsed < datetime.now():
                    parsed = parsed.replace(year=datetime.now().year + 1)
            return parsed.strftime("%Y-%m-%d")
        except Exception as e:
            logger.debug(f"Failed to parse date '{match.group(1)}': {e}")

    pattern2 = r'(\d{4}-\d{2}-\d{2})'
    match = re.search(pattern2, text)
    if match:
        return match.group(1)

    pattern3 = r'(?:in|within)\s+(\d+)\s+(day|week|month)s?'
    match = re.search(pattern3, text, re.IGNORECASE)
    if match:
        count = int(match.group(1))
        unit = match.group(2).lower()
        delta = {
            'day': timedelta(days=count),
            'week': timedelta(weeks=count),
            'month': timedelta(days=count * 30),
        }.get(unit)
        if delta:
            return (datetime.now() + delta).strftime("%Y-%m-%d")

    return None
