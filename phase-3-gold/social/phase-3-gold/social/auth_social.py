#!/usr/bin/env python3
"""
Social Media Authentication - Manual session initialization

This script opens a browser for manual login and saves the session
for automated posting.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import time

def authenticate_platform(platform_name: str, url: str, session_dir: Path):
    """
    Open browser for manual authentication and save session.

    Args:
        platform_name: Name of platform (LinkedIn, Facebook, etc.)
        url: Platform URL to open
        session_dir: Directory to save session data
    """
    print(f"\n{'='*60}")
    print(f"  Authenticating {platform_name.upper()}")
    print(f"{'='*60}")
    print(f"Session will be saved to: {session_dir}")
    print("\nSteps:")
    print("1. Browser will open automatically")
    print("2. Login manually to your account")
    print("3. Complete any 2FA verification if required")
    print("4. Wait for homepage to fully load")
    print("5. Return to terminal and press Enter")
    print("6. Session will be saved automatically")
    print(f"{'='*60}\n")

    input("Press Enter to open browser...")

    try:
        with sync_playwright() as p:
            # Launch visible browser
            browser = p.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-dev-shm-usage'
                ]
            )

            # Create context with session persistence
            context = browser.new_context(
                user_data_dir=str(session_dir),
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )

            page = context.new_page()

            print(f"\n✅ Browser opened: {url}")
            print("Navigating to platform...")

            page.goto(url, wait_until='networkidle')

            print("\n" + "="*60)
            print("  ⚠️  PLEASE LOGIN NOW IN THE BROWSER")
            print("="*60)
            print("\nAfter successful login and homepage loads:")
            input("Press Enter in this terminal to save session...")

            print("\n💾 Saving session...")
            time.sleep(2)  # Give time for any final cookies to set

            # Close browser - session is saved
            context.close()
            browser.close()

        print(f"✅ {platform_name.upper()} session saved successfully!\n")
        return True

    except Exception as e:
        print(f"\n❌ Error during authentication: {e}")
        print(f"Session may not be saved properly.")
        return False

def main():
    """Main authentication workflow"""
    social_dir = Path(__file__).parent

    print("\n🔐 Social Media Session Authentication Tool")
    print("=" * 60)
    print("\nThis tool will open browsers for you to login manually.")
    print("Sessions will be saved for automated posting.\n")
    print("Available platforms:")
    print("1. LinkedIn only")
    print("2. Facebook only")
    print("3. Both LinkedIn and Facebook")

    choice = input("\nSelect option (1/2/3): ").strip()

    success_count = 0
    total_count = 0

    if choice in ['1', '3']:
        total_count += 1
        linkedin_session = social_dir / 'linkedin-session'
        linkedin_session.mkdir(exist_ok=True)
        if authenticate_platform('LinkedIn', 'https://www.linkedin.com', linkedin_session):
            success_count += 1

    if choice in ['2', '3']:
        total_count += 1
        facebook_session = social_dir / 'facebook-session'
        facebook_session.mkdir(exist_ok=True)
        if authenticate_platform('Facebook', 'https://www.facebook.com', facebook_session):
            success_count += 1

    # Summary
    print("\n" + "="*60)
    print("  AUTHENTICATION SUMMARY")
    print("="*60)
    print(f"✅ Successfully saved: {success_count}/{total_count} sessions")

    if success_count == total_count:
        print("\n🎉 All sessions saved successfully!")
        print("\nNext steps:")
        print("1. Run social executor:")
        print("   python social_executor.py --vault-path ../../AI_Employee_Vault")
        print("\n2. Create a test post in AI_Employee_Vault/Approved/")
    else:
        print("\n⚠️  Some sessions failed. Please try again.")

    print("="*60 + "\n")

if __name__ == '__main__':
    main()
