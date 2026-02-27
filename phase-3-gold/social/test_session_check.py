#!/usr/bin/env python3
"""Quick session check"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

session_dir = Path("x-session")

print("Testing X/Twitter session...")
with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        user_data_dir=str(session_dir),
        headless=False,  # VISIBLE to see what's happening
        viewport={'width': 1920, 'height': 1080}
    )

    page = context.new_page()
    page.goto("https://x.com", wait_until='networkidle')

    print(f"Current URL: {page.url}")

    # Wait 10 seconds so you can see the page
    print("Waiting 10 seconds - check if logged in...")
    page.wait_for_timeout(10000)

    if '/login' in page.url.lower():
        print("❌ NOT logged in - session expired")
    else:
        print("✅ Logged in!")

    context.close()
