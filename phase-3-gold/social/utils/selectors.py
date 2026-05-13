"""
Selectors Utility - Fallback DOM selector hierarchies for platform UI resilience

This module provides helper functions to try multiple DOM selectors in order,
increasing resilience to platform UI changes.
"""

from typing import List, Optional, Callable, Any
from playwright.sync_api import Page, ElementHandle, TimeoutError as PlaywrightTimeoutError


def fallback_selector_hierarchy(
    page: Page,
    selectors: List[str],
    timeout_ms: int = 5000,
    operation: str = "click"
) -> Optional[ElementHandle]:
    """
    Try multiple selectors in order until one succeeds.

    Args:
        page: Playwright Page object
        selectors: List of CSS selectors to try in order (first = preferred)
        timeout_ms: Timeout in milliseconds for each selector attempt
        operation: Type of operation ("click", "fill", "find") - used for logging

    Returns:
        ElementHandle if selector found, None if all selectors fail
    """
    for i, selector in enumerate(selectors):
        try:
            # Try to find element with this selector
            element = page.wait_for_selector(selector, timeout=timeout_ms, state="visible")

            if element:
                # Log which selector succeeded (for debugging/monitoring)
                if i > 0:
                    print(f"Warning: Primary selector failed, used fallback #{i+1}: {selector}")
                return element

        except PlaywrightTimeoutError:
            # This selector didn't work, try next one
            continue
        except Exception as e:
            # Unexpected error, log and try next selector
            print(f"Error with selector '{selector}': {e}")
            continue

    # All selectors failed
    print(f"Error: All selectors failed for {operation} operation")
    print(f"Attempted selectors: {selectors}")
    return None


def try_click_with_fallback(
    page: Page,
    selectors: List[str],
    timeout_ms: int = 5000
) -> bool:
    """
    Try to click an element using fallback selector hierarchy.

    Args:
        page: Playwright Page object
        selectors: List of CSS selectors to try
        timeout_ms: Timeout per selector

    Returns:
        True if click succeeded, False if all selectors failed
    """
    element = fallback_selector_hierarchy(page, selectors, timeout_ms, operation="click")

    if element:
        try:
            element.click()
            return True
        except Exception as e:
            print(f"Error clicking element: {e}")
            return False

    return False


def try_fill_with_fallback(
    page: Page,
    selectors: List[str],
    text: str,
    timeout_ms: int = 5000
) -> bool:
    """
    Try to fill text into an element using fallback selector hierarchy.

    Args:
        page: Playwright Page object
        selectors: List of CSS selectors to try
        text: Text to fill
        timeout_ms: Timeout per selector

    Returns:
        True if fill succeeded, False if all selectors failed
    """
    element = fallback_selector_hierarchy(page, selectors, timeout_ms, operation="fill")

    if element:
        try:
            element.fill(text)
            return True
        except Exception as e:
            print(f"Error filling element: {e}")
            return False

    return False


def find_element_with_fallback(
    page: Page,
    selectors: List[str],
    timeout_ms: int = 5000
) -> Optional[ElementHandle]:
    """
    Find an element using fallback selector hierarchy.

    Args:
        page: Playwright Page object
        selectors: List of CSS selectors to try
        timeout_ms: Timeout per selector

    Returns:
        ElementHandle if found, None if all selectors failed
    """
    return fallback_selector_hierarchy(page, selectors, timeout_ms, operation="find")
