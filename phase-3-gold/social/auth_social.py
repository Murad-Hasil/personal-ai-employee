#!/usr/bin/env python3
"""
Social Media Session Initialization Script

This interactive script guides users through manual login to social media platforms
(LinkedIn, X, Facebook, Instagram) and saves persistent browser sessions for
automated posting.

Usage:
    python auth_social.py

The script will:
1. Launch a visible Chromium browser for each platform
2. Prompt user to log in manually (including MFA if required)
3. Save session cookies and localStorage to [platform]-session/ directories
4. Verify session persistence by reloading in a new context
"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, BrowserContext


# Platform configurations
PLATFORMS = {
    'linkedin': {
        'name': 'LinkedIn',
        'url': 'https://www.linkedin.com',
        'verify_selector': '[aria-label="Start a post"]',  # Indicates logged-in state
        'session_dir': 'linkedin-session'
    },
    'x': {
        'name': 'X (Twitter)',
        'url': 'https://x.com',
        'verify_selector': '[data-testid="SideNav_NewTweet_Button"]',  # Tweet button
        'session_dir': 'x-session'
    },
    'facebook': {
        'name': 'Facebook',
        'url': 'https://www.facebook.com',
        'verify_selector': '[aria-label="Write a post..."]',  # Post composer
        'session_dir': 'facebook-session'
    },
    'instagram': {
        'name': 'Instagram',
        'url': 'https://www.instagram.com',
        'verify_selector': '[aria-label="New post"]',  # New post button
        'session_dir': 'instagram-session'
    }
}


def get_session_dir(platform_key: str) -> Path:
    """Get absolute path to platform session directory."""
    # Assume script is in phase-3-gold/social/
    script_dir = Path(__file__).parent
    return script_dir / PLATFORMS[platform_key]['session_dir']


def initialize_platform_session(platform_key: str) -> bool:
    """
    Initialize browser session for a single platform.

    Args:
        platform_key: Platform identifier ('linkedin', 'x', 'facebook', 'instagram')

    Returns:
        True if session initialized successfully, False otherwise
    """
    config = PLATFORMS[platform_key]
    platform_name = config['name']
    platform_url = config['url']
    verify_selector = config['verify_selector']
    session_dir = get_session_dir(platform_key)

    print(f"\n{'='*60}")
    print(f"  Initializing {platform_name} Session")
    print(f"{'='*60}\n")

    with sync_playwright() as p:
        # Create persistent context (saves cookies/localStorage)
        print(f"[{platform_name}] Creating persistent browser context...")
        session_dir.mkdir(parents=True, exist_ok=True)

        # Launch persistent context (visible browser for manual login)
        print(f"[{platform_name}] Opening browser for login...")
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(session_dir),
            headless=False,  # VISIBLE for manual login
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox'
            ],
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        page = context.new_page()

        # Navigate to platform
        print(f"[{platform_name}] Navigating to {platform_url}...")
        page.goto(platform_url)

        # Prompt user to log in
        print(f"\n{'─'*60}")
        print(f"  MANUAL LOGIN REQUIRED")
        print(f"{'─'*60}")
        print(f"\nPlease log in to {platform_name} in the browser window.")
        print("Complete any required steps:")
        print("  - Enter your username and password")
        print("  - Complete 2FA/MFA if prompted")
        print("  - Accept any terms or permissions")
        print("\nOnce you are FULLY logged in and see your feed/homepage,")
        input(f"press Enter to continue... ")

        # Verify login by checking for logged-in indicator
        print(f"\n[{platform_name}] Verifying login...")
        try:
            page.wait_for_selector(verify_selector, timeout=5000)
            print(f"[{platform_name}] ✅ Login verified!")
        except Exception:
            print(f"[{platform_name}] ⚠️  Warning: Could not verify login selector.")
            print(f"[{platform_name}]     Session may still work. Continuing...")

        # Save session (close context to flush cookies)
        print(f"[{platform_name}] Saving session to {session_dir}/")
        context.close()
        print(f"[{platform_name}] ✅ Session saved!")

        # Verify session persistence
        print(f"[{platform_name}] Verifying session persistence...")
        context2 = p.chromium.launch_persistent_context(
            user_data_dir=str(session_dir),
            headless=False,
            viewport={'width': 1920, 'height': 1080}
        )
        page2 = context2.new_page()
        page2.goto(platform_url)

        try:
            page2.wait_for_selector(verify_selector, timeout=10000)
            print(f"[{platform_name}] ✅ Session verified (re-login not required)!")
            success = True
        except Exception:
            print(f"[{platform_name}] ❌ Session verification failed.")
            print(f"[{platform_name}]     You may need to log in again when using the executor.")
            success = False

        context2.close()

        return success


def main():
    """Main entry point for session initialization."""
    print("\n" + "="*60)
    print("  Social Media Session Initialization")
    print("  Personal AI Employee - Phase 3 Gold Tier")
    print("="*60)
    print("\nThis script will guide you through logging in to:")
    print("  1. LinkedIn")
    print("  2. X (Twitter)")
    print("  3. Facebook")
    print("  4. Instagram")
    print("\nEach platform requires manual login in a visible browser.")
    print("Sessions will be saved for automated posting.\n")

    input("Press Enter to begin, or Ctrl+C to cancel... ")

    results = {}

    for platform_key in ['linkedin', 'x', 'facebook', 'instagram']:
        success = initialize_platform_session(platform_key)
        results[platform_key] = success

    # Summary
    print("\n" + "="*60)
    print("  Session Initialization Complete")
    print("="*60 + "\n")

    for platform_key, success in results.items():
        platform_name = PLATFORMS[platform_key]['name']
        status = "✅ SUCCESS" if success else "❌ FAILED"
        print(f"  {platform_name:20} {status}")

    successful = sum(results.values())
    total = len(results)

    print(f"\n  Total: {successful}/{total} platforms initialized successfully")

    if successful == total:
        print("\n🎉 All sessions initialized! You can now use social_executor.py")
    elif successful > 0:
        print("\n⚠️  Some sessions failed. You can re-run this script to retry.")
    else:
        print("\n❌ All sessions failed. Check your network and try again.")

    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Session initialization cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        sys.exit(1)
