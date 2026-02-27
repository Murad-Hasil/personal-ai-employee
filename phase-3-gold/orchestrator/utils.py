"""Utility functions for Phase 3 Gold Tier."""
import re
from datetime import datetime, date, timedelta
from typing import Dict, List, Tuple
import pandas as pd


def parse_markdown_table(markdown_text: str) -> List[Dict[str, str]]:
    """
    Parse a Markdown table into a list of dictionaries.
    
    Args:
        markdown_text: Markdown content containing a table
    
    Returns:
        List of dicts, one per row
    """
    # Find table in markdown
    lines = markdown_text.strip().split('\n')
    
    table_lines = []
    in_table = False
    
    for line in lines:
        if '|' in line:
            in_table = True
            table_lines.append(line)
        elif in_table:
            # Table ended
            break
    
    if not table_lines:
        return []
    
    # Parse header
    header_line = table_lines[0]
    headers = [h.strip() for h in header_line.split('|') if h.strip()]
    
    # Skip separator line
    data_lines = table_lines[2:] if len(table_lines) > 2 else []
    
    result = []
    for line in data_lines:
        if not line.strip():
            continue
        
        cells = [c.strip() for c in line.split('|') if c.strip() or c == '']
        
        # Pad cells to match header length
        while len(cells) < len(headers):
            cells.append('')
        
        row_dict = {headers[i]: cells[i] if i < len(cells) else '' for i in range(len(headers))}
        result.append(row_dict)
    
    return result


def format_currency(amount: float, currency: str = "USD") -> str:
    """
    Format a number as currency.
    
    Args:
        amount: Numeric amount
        currency: Currency code (default USD)
    
    Returns:
        Formatted string like "$12,000.00"
    """
    if currency == "USD":
        return f"${amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"


def calculate_pro_rata_status(
    actual: float,
    target: float,
    start_date: date,
    end_date: date,
    current_date: date
) -> Tuple[str, float, float]:
    """
    Calculate pro-rata revenue status with tolerance bands.
    
    Args:
        actual: Actual revenue to date
        target: Target revenue for the period
        start_date: Period start date
        end_date: Period end date
        current_date: Current date
    
    Returns:
        tuple: (status, actual_pct, expected_pct)
            status: "pending" | "on-track" | "at-risk" | "behind" | "overdue"
            actual_pct: Actual as percentage of target
            expected_pct: Expected percentage based on time elapsed
    """
    # Edge case: future period
    if current_date < start_date:
        return "pending", 0.0, 0.0
    
    # Edge case: period completed
    if current_date > end_date:
        actual_pct = (actual / target * 100) if target > 0 else 0
        return "overdue", actual_pct, 100.0
    
    # Edge case: zero target
    if target == 0:
        return "on-track", 0.0, 0.0
    
    # Calculate percentages
    total_days = (end_date - start_date).days
    elapsed_days = (current_date - start_date).days
    
    expected_pct = (elapsed_days / total_days * 100) if total_days > 0 else 0
    actual_pct = (actual / target * 100)
    
    # Variance calculation
    variance_pct = actual_pct - expected_pct
    
    # Apply tolerance bands
    if variance_pct >= -10:
        status = "on-track"
    elif variance_pct >= -25:
        status = "at-risk"
    else:
        status = "behind"
    
    return status, actual_pct, expected_pct


def get_week_boundaries(ref_date: date) -> Tuple[date, date]:
    """
    Get the Monday-Sunday boundaries for the week containing ref_date.
    
    Args:
        ref_date: Reference date
    
    Returns:
        tuple: (week_start: Monday, week_end: Sunday)
    """
    # ISO week: Monday = 0, Sunday = 6
    days_since_monday = ref_date.weekday()
    week_start = ref_date - timedelta(days=days_since_monday)
    week_end = week_start + timedelta(days=6)
    
    return week_start, week_end


def should_generate_briefing(current_datetime: datetime, vault_path) -> bool:
    """
    Check if CEO briefing should be generated.
    
    Conditions:
    1. Current day is Monday (weekday == 0)
    2. Current time >= 8:00 AM
    3. No briefing file exists for this week's Monday
    
    Args:
        current_datetime: Current datetime
        vault_path: Path to vault (for checking briefing file)
    
    Returns:
        bool: True if briefing should be generated
    """
    from pathlib import Path
    
    # Check if Monday
    if current_datetime.weekday() != 0:
        return False
    
    # Check if after 8 AM
    if current_datetime.hour < 8:
        return False
    
    # Check if briefing already exists for this week
    week_start, _ = get_week_boundaries(current_datetime.date())
    briefing_file = Path(vault_path) / "Briefings" / f"BRIEFING_{week_start.strftime('%Y-%m-%d')}.md"
    
    return not briefing_file.exists()
