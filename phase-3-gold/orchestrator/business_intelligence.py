"""
Business intelligence module - compatibility wrapper.

This module has been refactored to comply with the 200-line constitution limit.
The functionality is now split across:
- business_tracking.py: Data loading (goals, transactions)
- revenue_calculator.py: Status calculation and dashboard updates

This file maintains backwards compatibility by re-exporting all functions.
"""

from .business_tracking import load_business_goals, load_transactions
from .revenue_calculator import calculate_revenue_status, update_dashboard_revenue

__all__ = [
    'load_business_goals',
    'load_transactions',
    'calculate_revenue_status',
    'update_dashboard_revenue'
]
