"""
Screenshot Utility - Capture and save post publication screenshots

This module provides functions to capture screenshots of published posts
for audit trail and transparency purposes.
"""

from pathlib import Path
from datetime import datetime
from typing import Optional
from playwright.sync_api import Page, ElementHandle


def capture_screenshot(
    page: Page,
    element: Optional[ElementHandle] = None,
    full_page: bool = False
) -> bytes:
    """
    Capture screenshot of page or specific element.

    Args:
        page: Playwright Page object
        element: Optional ElementHandle to screenshot (None = full viewport)
        full_page: If True, capture entire scrollable page

    Returns:
        Screenshot as bytes (PNG format)
    """
    if element:
        # Screenshot specific element
        screenshot_bytes = element.screenshot(type='png')
    else:
        # Screenshot full viewport or full page
        screenshot_bytes = page.screenshot(type='png', full_page=full_page)

    return screenshot_bytes


def save_to_logs(
    screenshot_bytes: bytes,
    platform: str,
    logs_dir: Path
) -> Path:
    """
    Save screenshot to Logs/Screenshots/ directory with timestamped filename.

    Args:
        screenshot_bytes: Screenshot data as bytes
        platform: Platform name (e.g., 'linkedin', 'x', 'facebook')
        logs_dir: Path to AI_Employee_Vault/Logs directory

    Returns:
        Path to saved screenshot file
    """
    # Ensure Screenshots directory exists
    screenshots_dir = logs_dir / "Screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    # Generate timestamped filename: platform_YYYYMMDDTHHMMSS.png
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    filename = f"{platform}_{timestamp}.png"
    screenshot_path = screenshots_dir / filename

    # Write screenshot to file
    screenshot_path.write_bytes(screenshot_bytes)

    return screenshot_path


def capture_and_save(
    page: Page,
    platform: str,
    logs_dir: Path,
    element: Optional[ElementHandle] = None,
    full_page: bool = False
) -> Path:
    """
    Convenience function to capture and save screenshot in one call.

    Args:
        page: Playwright Page object
        platform: Platform name
        logs_dir: Path to AI_Employee_Vault/Logs directory
        element: Optional ElementHandle to screenshot
        full_page: If True, capture entire scrollable page

    Returns:
        Path to saved screenshot file
    """
    screenshot_bytes = capture_screenshot(page, element, full_page)
    screenshot_path = save_to_logs(screenshot_bytes, platform, logs_dir)

    return screenshot_path


def wait_and_capture(
    page: Page,
    platform: str,
    logs_dir: Path,
    wait_seconds: int = 2,
    selector: Optional[str] = None
) -> Path:
    """
    Wait for UI stabilization, optionally wait for element, then capture screenshot.

    Args:
        page: Playwright Page object
        platform: Platform name
        logs_dir: Path to AI_Employee_Vault/Logs directory
        wait_seconds: Seconds to wait for UI stabilization
        selector: Optional CSS selector to wait for before capturing

    Returns:
        Path to saved screenshot file
    """
    # Wait for optional element
    if selector:
        try:
            page.wait_for_selector(selector, timeout=10000)
        except Exception:
            # If selector not found, continue anyway (best effort)
            pass

    # Wait for UI stabilization
    page.wait_for_timeout(wait_seconds * 1000)

    # Capture screenshot
    return capture_and_save(page, platform, logs_dir, full_page=False)
