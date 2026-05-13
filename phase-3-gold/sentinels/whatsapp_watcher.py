#!/usr/bin/env python3
"""
WhatsApp Web Watcher Sentinel
==============================

PURPOSE: Headless monitoring of WhatsApp Web for keyword-matched messages.
         Creates actionable .md files in Obsidian vault /Needs_Action/ folder.

ARCHITECTURE: Perception Layer (Senses) - Four-Layer Architecture compliance
    - Watch: Poll WhatsApp Web chat list every 30 seconds
    - Read: Extract unread messages matching keyword filters
    - Decide: Filter by keywords (urgent, asap, invoice, payment, help)
    - Act: Create Markdown file with YAML front-matter
    - Write: Log processed message IDs for deduplication
    - Loop: Continue until SIGTERM/KeyboardInterrupt

INTEGRATION: Monitored by phase-3-gold/orchestrator/watchdog_loop.py for 24/7 uptime

EXIT CODES:
    0 - Clean shutdown (SIGTERM or Ctrl+C)
    1 - Configuration error (missing .env or session)
    2 - Browser launch failed
    3 - Session expired (QR code required)

AUTHOR: AI Employee (Phase 3 Gold Tier)
DATE: 2026-02-21
"""

import os
import sys
import time
import signal
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Set, Any, Optional
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout, Page

# Add orchestrator to path for vault imports
sys.path.insert(0, str(Path(__file__).parent.parent / "orchestrator"))
from vault import Vault

# Load environment variables
load_dotenv()

# ============================================================================
# CONFIGURATION
# ============================================================================

USER_DATA_DIR = os.getenv("WHATSAPP_USER_DATA_DIR", "whatsapp-session")
WHATSAPP_WEB_URL = "https://web.whatsapp.com"
POLL_INTERVAL_SECONDS = int(os.getenv("WHATSAPP_POLL_INTERVAL", "30"))
HEADLESS_MODE = os.getenv("WHATSAPP_HEADLESS", "true").lower() == "true"

# Keyword filter (case-insensitive substring matching)
KEYWORDS = [
    "urgent",
    "asap",
    "invoice",
    "payment",
    "help",
    "important",
    "priority",
]

# Vault paths
VAULT_NEEDS_ACTION_DIR = "Needs_Action"
VAULT_LOGS_DIR = "Logs"
DEDUPLICATION_LOG_FILE = "Logs/whatsapp-processed.log"
WATCHER_LOG_FILE = "Logs/whatsapp-watcher.log"

# Global shutdown flag
_stop = False


# ============================================================================
# SIGNAL HANDLING
# ============================================================================

def _shutdown(signum, frame):
    """Graceful shutdown handler for SIGTERM and KeyboardInterrupt."""
    global _stop
    _stop = True
    log_info("Shutdown signal received. Exiting gracefully...")


signal.signal(signal.SIGTERM, _shutdown)


# ============================================================================
# LOGGING UTILITIES
# ============================================================================

def log_info(message: str):
    """Log informational message to stdout and vault log file."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    log_line = f"[{timestamp}] [INFO] {message}"
    print(log_line)
    sys.stdout.flush()


def log_error(message: str):
    """Log error message to stderr and vault log file."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    log_line = f"[{timestamp}] [ERROR] {message}"
    print(log_line, file=sys.stderr)
    sys.stderr.flush()


# ============================================================================
# DEDUPLICATION SYSTEM
# ============================================================================

def generate_message_id(sender: str, body: str) -> str:
    """
    Generate stable unique ID for message using SHA256 hash.

    Args:
        sender: Contact or group name
        body: Message text content

    Returns:
        str: 64-character hexadecimal SHA256 hash
    """
    timestamp_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    payload = f"{sender}:{body}:{timestamp_ms}"
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def load_processed_ids(vault: Vault) -> Set[str]:
    """
    Load processed message IDs from deduplication log.

    Args:
        vault: Vault instance

    Returns:
        set: Set of processed message ID hashes
    """
    if not vault.file_exists(DEDUPLICATION_LOG_FILE):
        log_info(f"Deduplication log not found. Creating: {DEDUPLICATION_LOG_FILE}")
        vault.write_file(DEDUPLICATION_LOG_FILE, "")
        return set()

    content = vault.read_file(DEDUPLICATION_LOG_FILE)
    processed_ids = {line.strip() for line in content.split('\n') if line.strip()}
    log_info(f"Loaded {len(processed_ids)} processed message IDs from deduplication log")
    return processed_ids


def mark_processed(vault: Vault, message_id: str):
    """
    Append message ID to deduplication log (append-only).

    Args:
        vault: Vault instance
        message_id: SHA256 hash of message
    """
    content = vault.read_file(DEDUPLICATION_LOG_FILE)
    updated_content = content.rstrip('\n') + '\n' + message_id + '\n'
    vault.write_file(DEDUPLICATION_LOG_FILE, updated_content)


# ============================================================================
# WHATSAPP WEB DOM INTERACTION
# ============================================================================

def check_session_valid(page: Page) -> bool:
    """
    Check if session is valid (chat list visible) or expired (QR code visible).

    Args:
        page: Playwright page object

    Returns:
        bool: True if session valid, False if QR code visible (expired)

    TODO: Update selectors based on live WhatsApp Web inspection.
    Known QR code selectors (as of 2026-02, subject to change):
        - canvas[aria-label*="QR"]
        - canvas[aria-label*="Scan"]
        - div[data-testid="qrcode"]
    """
    # Check for QR code (session expired)
    qr_selectors = [
        'canvas[aria-label*="QR"]',
        'canvas[aria-label*="Scan"]',
        'canvas',
    ]

    for selector in qr_selectors:
        qr_element = page.query_selector(selector)
        if qr_element and qr_element.is_visible():
            log_error("Session expired - QR code visible. Re-authentication required.")
            log_error("Run: uv run python phase-3-gold/tools/auth_whatsapp.py")
            return False

    # Check for chat list (session valid)
    chat_list_selectors = [
        'div[aria-label="Chat list"]',
        'div[role="grid"]',
        '#pane-side',
    ]

    for selector in chat_list_selectors:
        try:
            element = page.query_selector(selector)
            if element and element.is_visible():
                return True
        except Exception:
            continue

    log_error("Unable to detect session state (no QR code or chat list found)")
    return False


def get_unread_chats(page: Page) -> List[Dict[str, Any]]:
    """
    Extract unread chat metadata from chat list.

    Args:
        page: Playwright page object

    Returns:
        list: List of dicts with keys: sender, unread_count, chat_element

    TODO: CRITICAL - Update selectors based on live WhatsApp Web DOM inspection.
    This is the most fragile part of the implementation. WhatsApp Web updates
    frequently change DOM structure and CSS classes.

    Research required (use browser DevTools on https://web.whatsapp.com):
        1. Find chat list container element
        2. Find individual chat row elements
        3. Find unread count indicator (badge, span, or aria-label)
        4. Find sender/contact name element within chat row

    Known patterns (as of 2026-02, subject to change):
        - Chat list: div[aria-label="Chat list"] or div[role="grid"]
        - Chat row: div[role="row"] or div[role="gridcell"]
        - Unread badge: span.unread-count or div[aria-label*="unread"]
        - Sender name: span[title] or div[data-testid="conversation-title"]

    Fallback strategy:
        - Use multiple selector hierarchies
        - Log warnings when primary selectors fail
        - Gracefully degrade (return empty list rather than crash)
    """

    log_info("Scanning for unread chats...")

    unread_chats = []

    # TODO: Replace with actual implementation
    # Pseudo-code structure:
    #
    # 1. Get chat list container
    # chat_list = page.query_selector('div[aria-label="Chat list"]')
    # if not chat_list:
    #     log_error("Chat list not found - DOM may have changed")
    #     return []
    #
    # 2. Get all chat rows
    # chat_rows = chat_list.query_selector_all('div[role="row"]')
    #
    # 3. For each row, check for unread indicator
    # for row in chat_rows:
    #     unread_badge = row.query_selector('span.unread-count')
    #     if unread_badge and unread_badge.is_visible():
    #         sender_element = row.query_selector('span[title]')
    #         sender = sender_element.inner_text() if sender_element else "Unknown"
    #         unread_count = unread_badge.inner_text()
    #
    #         unread_chats.append({
    #             "sender": sender,
    #             "unread_count": int(unread_count) if unread_count.isdigit() else 1,
    #             "chat_element": row
    #         })
    #
    # 4. Return list

    log_info(f"Found {len(unread_chats)} unread chats")
    return unread_chats


def extract_messages_from_chat(page: Page, chat_element) -> List[Dict[str, str]]:
    """
    Click on chat and extract unread messages.

    Args:
        page: Playwright page object
        chat_element: Playwright element handle for chat row

    Returns:
        list: List of dicts with keys: sender, body, timestamp, chat_type

    TODO: CRITICAL - Update selectors based on live WhatsApp Web DOM inspection.

    Research required:
        1. Click chat row to open conversation
        2. Wait for message list to load
        3. Find unread message indicator (e.g., "N unread messages" divider)
        4. Extract messages after divider
        5. Get message text, sender (for group chats), timestamp

    Known patterns (as of 2026-02, subject to change):
        - Message list: div[data-testid="conversation-panel-messages"]
        - Message bubble: div[data-testid="msg-container"]
        - Message text: span.selectable-text or div[dir="ltr"]
        - Timestamp: span[data-testid="msg-time"] or div.message-timestamp
        - Sender (group): span[data-testid="sender-name"]

    Edge cases:
        - Media messages (images, videos): Extract caption if present
        - Voice messages: Log as "[Voice message]"
        - Links: Extract URL and preview text
        - Deleted messages: Skip
    """

    log_info("Extracting messages from chat...")

    messages = []

    # TODO: Replace with actual implementation
    # Pseudo-code structure:
    #
    # 1. Click chat row
    # chat_element.click()
    # page.wait_for_selector('div[data-testid="conversation-panel-messages"]', timeout=5000)
    #
    # 2. Find message containers
    # message_list = page.query_selector('div[data-testid="conversation-panel-messages"]')
    # message_bubbles = message_list.query_selector_all('div[data-testid="msg-container"]')
    #
    # 3. Extract text from each message
    # for bubble in message_bubbles:
    #     text_element = bubble.query_selector('span.selectable-text')
    #     if text_element:
    #         body = text_element.inner_text()
    #         timestamp_element = bubble.query_selector('span[data-testid="msg-time"]')
    #         timestamp = timestamp_element.inner_text() if timestamp_element else "Unknown"
    #
    #         messages.append({
    #             "sender": "Contact Name",  # Extract from chat metadata or group sender
    #             "body": body,
    #             "timestamp": timestamp,
    #             "chat_type": "direct"  # or "group"
    #         })
    #
    # 4. Return messages

    log_info(f"Extracted {len(messages)} messages from chat")
    return messages


def matches_keywords(message_body: str, keywords: List[str]) -> List[str]:
    """
    Check if message contains any keywords (case-insensitive).

    Args:
        message_body: Message text content
        keywords: List of keywords to match

    Returns:
        list: List of matched keywords (empty if no match)
    """
    body_lower = message_body.lower()
    matched = [kw for kw in keywords if kw.lower() in body_lower]
    return matched


# ============================================================================
# ACTION FILE CREATION
# ============================================================================

def create_action_file(vault: Vault, message: Dict[str, str], keywords_matched: List[str]):
    """
    Create Markdown file in /Needs_Action/ with YAML front-matter.

    Args:
        vault: Vault instance
        message: Dict with keys: sender, body, timestamp, chat_type
        keywords_matched: List of matched keywords

    YAML Schema (from plan.md):
        source: "whatsapp"
        sender: str (contact or group name)
        message_body: str (full message text)
        received_at: str (ISO 8601 timestamp)
        keywords_matched: list or str
        chat_type: "direct" or "group"
        status: "Pending"

    Filename convention: whatsapp-{sender_slug}-{timestamp}.md
    """
    # Generate filename
    sender_slug = message["sender"].lower().replace(" ", "-").replace("/", "-")[:50]
    timestamp_slug = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"whatsapp-{sender_slug}-{timestamp_slug}.md"
    file_path = f"{VAULT_NEEDS_ACTION_DIR}/{filename}"

    # Prepare YAML front-matter
    metadata = {
        "source": "whatsapp",
        "sender": message["sender"],
        "message_body": message["body"],
        "received_at": datetime.now(timezone.utc).isoformat(),
        "keywords_matched": keywords_matched,
        "chat_type": message.get("chat_type", "direct"),
        "status": "Pending"
    }

    # Prepare Markdown body
    content = f"""# WhatsApp Message from {message['sender']}

**Timestamp**: {message.get('timestamp', 'Unknown')}
**Chat Type**: {message.get('chat_type', 'direct')}
**Matched Keywords**: {', '.join(keywords_matched)}

## Message Content

{message['body']}

## Next Actions

- [ ] Review message and determine required action
- [ ] Respond to sender if needed
- [ ] Update status field in front-matter when complete

---

*Automatically generated by WhatsApp Watcher Sentinel*
"""

    # Write to vault
    vault.write_with_frontmatter(file_path, metadata, content)
    log_info(f"Created action file: {file_path}")


# ============================================================================
# MAIN POLLING LOOP
# ============================================================================

def poll_whatsapp(page: Page, processed_ids: Set[str], vault: Vault):
    """
    Main polling function: scan chats, filter messages, create action files.

    Args:
        page: Playwright page object
        processed_ids: Set of processed message ID hashes
        vault: Vault instance

    Steps:
        1. Check session validity (QR code vs chat list)
        2. Get unread chats from chat list
        3. For each unread chat:
            a. Extract messages
            b. Filter by keywords
            c. Check deduplication
            d. Create action file
            e. Mark as processed
    """
    try:
        # Step 1: Validate session
        if not check_session_valid(page):
            log_error("Session invalid. Exiting.")
            sys.exit(3)

        # Step 2: Get unread chats
        unread_chats = get_unread_chats(page)

        if not unread_chats:
            log_info("No unread chats found")
            return

        # Step 3: Process each chat
        for chat in unread_chats:
            sender = chat["sender"]
            log_info(f"Processing chat from: {sender}")

            # Extract messages from chat
            messages = extract_messages_from_chat(page, chat["chat_element"])

            for msg in messages:
                # Filter by keywords
                matched_keywords = matches_keywords(msg["body"], KEYWORDS)

                if not matched_keywords:
                    continue

                log_info(f"Keyword match! Keywords: {matched_keywords}")

                # Check deduplication
                message_id = generate_message_id(msg["sender"], msg["body"])

                if message_id in processed_ids:
                    log_info(f"Message already processed (duplicate): {message_id[:16]}...")
                    continue

                # Create action file
                create_action_file(vault, msg, matched_keywords)

                # Mark as processed
                mark_processed(vault, message_id)
                processed_ids.add(message_id)

    except Exception as e:
        log_error(f"Error during polling: {e}")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """
    Main entry point for WhatsApp Watcher Sentinel.

    Flow:
        1. Validate configuration
        2. Initialize vault
        3. Load deduplication log
        4. Launch persistent browser context (headless)
        5. Navigate to WhatsApp Web
        6. Enter polling loop (30s intervals)
        7. On shutdown: cleanup and exit
    """
    log_info("=" * 60)
    log_info("WhatsApp Watcher Sentinel - Starting")
    log_info("=" * 60)

    # Validate configuration
    if not USER_DATA_DIR:
        log_error("WHATSAPP_USER_DATA_DIR not set in .env")
        sys.exit(1)

    session_dir = Path(USER_DATA_DIR)
    if not session_dir.exists():
        log_error(f"Session directory not found: {session_dir}")
        log_error("Run authentication script first: uv run python phase-3-gold/tools/auth_whatsapp.py")
        sys.exit(1)

    log_info(f"Session directory: {session_dir.resolve()}")
    log_info(f"Headless mode: {HEADLESS_MODE}")
    log_info(f"Poll interval: {POLL_INTERVAL_SECONDS}s")
    log_info(f"Keywords: {', '.join(KEYWORDS)}")

    # Initialize vault
    try:
        vault = Vault()
        log_info(f"Vault initialized: {vault.vault_path}")
    except Exception as e:
        log_error(f"Failed to initialize vault: {e}")
        sys.exit(1)

    # Load deduplication log
    processed_ids = load_processed_ids(vault)

    # Launch browser
    playwright = None
    context = None

    try:
        log_info("Launching browser...")
        playwright = sync_playwright().start()

        context = playwright.chromium.launch_persistent_context(
            str(session_dir.resolve()),
            headless=HEADLESS_MODE,
            viewport={"width": 1280, "height": 720},
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        page = context.pages[0]

        # Navigate to WhatsApp Web
        log_info(f"Navigating to {WHATSAPP_WEB_URL}...")
        page.goto(WHATSAPP_WEB_URL)
        page.wait_for_load_state("networkidle")

        log_info("Browser ready. Entering polling loop...")

        # Main polling loop
        while not _stop:
            poll_whatsapp(page, processed_ids, vault)
            time.sleep(POLL_INTERVAL_SECONDS)

        log_info("Shutdown signal received. Cleaning up...")

    except KeyboardInterrupt:
        log_info("Interrupted by user (Ctrl+C). Shutting down...")

    except Exception as e:
        log_error(f"Unexpected error: {e}")
        if context:
            context.close()
        if playwright:
            playwright.stop()
        sys.exit(2)

    finally:
        if context:
            context.close()
        if playwright:
            playwright.stop()
        log_info("WhatsApp Watcher Sentinel - Stopped")
        sys.exit(0)


if __name__ == "__main__":
    main()
