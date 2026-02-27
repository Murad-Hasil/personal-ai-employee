#!/usr/bin/env python3
"""Quick test to verify LinkedIn session is valid"""

from pathlib import Path
from playwright.sync_api import sync_playwright
import time

session_dir = Path(__file__).parent / 'linkedin-session'

print("Testing LinkedIn session...")
print(f"Session directory: {session_dir}")

with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        user_data_dir=str(session_dir),
        headless=False,
        viewport={'width': 1920, 'height': 1080}
    )

    page = context.new_page()
    print("Navigating to LinkedIn...")
    page.goto('https://www.linkedin.com', wait_until='networkidle')

    print("\n" + "="*60)
    print("Browser opened. Please check:")
    print("1. Are you logged in?")
    print("2. Can you see your feed?")
    print("="*60)

    input("\nPress Enter to check for 'Start a post' button...")

    # Try to find the post button
    selectors = [
        '[aria-label="Start a post"]',
        '[data-testid="share-box-input"]',
        '.share-box-input',
        'text="Start a post"'
    ]

    found = False
    for selector in selectors:
        try:
            element = page.query_selector(selector)
            if element and element.is_visible():
                print(f"✅ Found: {selector}")
                found = True
                break
        except Exception as e:
            print(f"❌ {selector}: {e}")

    if not found:
        print("\n⚠️  Could not find 'Start a post' button")
        print("This might mean:")
        print("1. You're not logged in")
        print("2. LinkedIn UI has changed")
        print("3. Page didn't load completely")
    else:
        print("\n✅ Session is valid! You are logged in.")

    input("\nPress Enter to close browser...")
    context.close()

print("\nTest complete!")
