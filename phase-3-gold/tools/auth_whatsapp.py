#!/usr/bin/env python3
"""
WhatsApp Web QR Code Authentication Script
===========================================

PURPOSE: One-time manual authentication to establish persistent browser session.

USAGE:
    uv run python phase-3-gold/tools/auth_whatsapp.py

REQUIREMENTS:
    - Playwright installed (`uv pip install playwright`)
    - Chromium binaries installed (`playwright install chromium`)
    - WHATSAPP_USER_DATA_DIR configured in .env
    - Physical mobile device with WhatsApp installed

EXIT CODES:
    0 - Authentication successful, session saved
    1 - Configuration error (missing .env or invalid paths)
    2 - Browser launch failed
    3 - Timeout waiting for authentication
    4 - User cancelled operation

AUTHOR: AI Employee (Phase 3 Gold Tier)
DATE: 2026-02-21
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# Load environment variables
load_dotenv()

# Configuration
USER_DATA_DIR = os.getenv("WHATSAPP_USER_DATA_DIR", "whatsapp-session")
WHATSAPP_WEB_URL = "https://web.whatsapp.com"
AUTH_TIMEOUT_SECONDS = int(os.getenv("WHATSAPP_AUTH_TIMEOUT", "120"))


def validate_configuration() -> Path:
    """
    Validate environment configuration and return session directory path.

    Returns:
        Path: Absolute path to user data directory

    Raises:
        SystemExit: If configuration is invalid (exit code 1)
    """
    if not USER_DATA_DIR:
        print("[ERROR] WHATSAPP_USER_DATA_DIR not set in .env file", file=sys.stderr)
        sys.exit(1)

    session_dir = Path(USER_DATA_DIR)

    # Create directory if it doesn't exist
    try:
        session_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        print(f"[ERROR] Failed to create session directory: {e}", file=sys.stderr)
        sys.exit(1)

    return session_dir.resolve()


def wait_for_qr_code(page, timeout_seconds: int = 10):
    """
    Wait for QR code canvas to appear on the page.

    Args:
        page: Playwright page object
        timeout_seconds: Maximum time to wait for QR code

    Returns:
        bool: True if QR code is visible, False otherwise
    """
    # TODO: Replace with actual WhatsApp Web QR code selector
    # Research required: Inspect live WhatsApp Web to find current selector
    # Known patterns (as of 2026-02, subject to change):
    #   - canvas[aria-label*="QR"]
    #   - canvas (first canvas element on page)
    #   - div[data-testid="qrcode"]

    qr_selectors = [
        'canvas[aria-label*="QR"]',
        'canvas[aria-label*="Scan"]',
        'canvas',  # Fallback: first canvas on page
    ]

    for selector in qr_selectors:
        try:
            element = page.wait_for_selector(selector, timeout=timeout_seconds * 1000, state="visible")
            if element:
                print(f"[INFO] QR code detected using selector: {selector}")
                return True
        except PlaywrightTimeout:
            continue

    return False


def wait_for_authentication_success(page, timeout_seconds: int):
    """
    Wait for successful authentication (QR code disappears, chat list appears).

    Args:
        page: Playwright page object
        timeout_seconds: Maximum time to wait for authentication

    Returns:
        bool: True if authentication successful, False if timeout

    TODO: Replace selectors with current WhatsApp Web DOM structure.
    Research required: Inspect authenticated WhatsApp Web to find chat list element.
    Known patterns (as of 2026-02, subject to change):
        - div[aria-label="Chat list"]
        - div[role="grid"] (chat list container)
        - div[data-testid="conversation-list"]
    """
    chat_list_selectors = [
        'div[aria-label="Chat list"]',
        'div[role="grid"]',
        'div[data-testid="conversation-list"]',
        '#pane-side',  # Fallback: sidebar container
    ]

    print(f"[INFO] Waiting up to {timeout_seconds} seconds for QR code scan...")
    print("[ACTION REQUIRED] Please scan the QR code with your mobile WhatsApp app.")

    start_time = time.time()

    while time.time() - start_time < timeout_seconds:
        # Check if chat list has appeared (indicates successful auth)
        for selector in chat_list_selectors:
            try:
                element = page.query_selector(selector)
                if element and element.is_visible():
                    print(f"[SUCCESS] Authentication successful! Chat list detected: {selector}")
                    return True
            except Exception:
                continue

        # Check if QR code is still visible (not yet scanned)
        if wait_for_qr_code(page, timeout_seconds=2):
            elapsed = int(time.time() - start_time)
            remaining = timeout_seconds - elapsed
            print(f"[WAITING] QR code still visible. {remaining}s remaining...", end='\r')

        time.sleep(2)

    print("\n[ERROR] Authentication timeout. QR code was not scanned in time.")
    return False


def main():
    """
    Main authentication flow.

    Steps:
        1. Validate configuration
        2. Launch visible browser with persistent context
        3. Navigate to WhatsApp Web
        4. Wait for QR code to appear
        5. Wait for user to scan QR code
        6. Verify authentication success
        7. Close browser (session auto-saved)
    """
    print("=" * 60)
    print("WhatsApp Web Authentication Script")
    print("=" * 60)

    # Step 1: Validate configuration
    session_dir = validate_configuration()
    print(f"[INFO] Session directory: {session_dir}")

    # Step 2: Launch browser (visible mode for QR code scanning)
    print("[INFO] Launching browser in visible mode...")

    playwright = None
    context = None

    try:
        playwright = sync_playwright().start()

        # Launch persistent context (session will be saved automatically)
        context = playwright.chromium.launch_persistent_context(
            str(session_dir),
            headless=False,  # MUST be visible for QR code scanning
            viewport={"width": 1280, "height": 720},
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        page = context.pages[0]  # Get first tab

        # Step 3: Navigate to WhatsApp Web
        print(f"[INFO] Navigating to {WHATSAPP_WEB_URL}...")
        page.goto(WHATSAPP_WEB_URL)
        page.wait_for_load_state("networkidle")

        # Step 4: Wait for QR code
        if not wait_for_qr_code(page, timeout_seconds=15):
            # Check if already authenticated (chat list visible)
            if page.query_selector('div[aria-label="Chat list"]'):
                print("[SUCCESS] Already authenticated! Session is active.")
                print("[INFO] You can now run the watcher in headless mode.")
                context.close()
                playwright.stop()
                sys.exit(0)
            else:
                print("[ERROR] QR code not found and not authenticated.", file=sys.stderr)
                print("[HINT] WhatsApp Web DOM may have changed. Check browser manually.", file=sys.stderr)
                context.close()
                playwright.stop()
                sys.exit(2)

        # Step 5-6: Wait for authentication
        if wait_for_authentication_success(page, AUTH_TIMEOUT_SECONDS):
            print("[SUCCESS] Session saved successfully!")
            print(f"[INFO] Session data stored in: {session_dir}")
            print("[NEXT STEP] You can now run 'whatsapp_watcher.py' in headless mode.")

            # Give user time to see success message before closing
            time.sleep(3)

            context.close()
            playwright.stop()
            sys.exit(0)
        else:
            print("[ERROR] Authentication failed or timed out.", file=sys.stderr)
            context.close()
            playwright.stop()
            sys.exit(3)

    except KeyboardInterrupt:
        print("\n[INFO] Operation cancelled by user.")
        if context:
            context.close()
        if playwright:
            playwright.stop()
        sys.exit(4)

    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}", file=sys.stderr)
        if context:
            context.close()
        if playwright:
            playwright.stop()
        sys.exit(2)


if __name__ == "__main__":
    main()
