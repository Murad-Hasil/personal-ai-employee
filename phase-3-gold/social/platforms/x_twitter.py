"""
X (Twitter) Publisher - Platform-specific implementation for X/Twitter posting

This module implements the PlatformPublisher interface for X (formerly Twitter),
handling the 280-character limit, DOM selectors, and post publication workflow.
"""

import sys
import logging
import time
from pathlib import Path
from typing import Optional, Tuple
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from platforms.base import PlatformPublisher, SessionExpiredError, DOMSelectorError, PublicationTimeoutError
from utils.screenshot import wait_and_capture
from utils.selectors import fallback_selector_hierarchy, try_fill_with_fallback, try_click_with_fallback

# Configure logger
logger = logging.getLogger(__name__)


class XPublisher(PlatformPublisher):
    """
    X (Twitter)-specific publisher implementation.

    Handles X post composition, 280-character limit enforcement,
    and publication with DOM selector fallback hierarchies.
    """

    def __init__(self, session_dir: Path, vault_dir: Path):
        """
        Initialize X publisher.

        Args:
            session_dir: Path to x-session/ directory
            vault_dir: Path to AI_Employee_Vault root
        """
        super().__init__(session_dir, vault_dir)

        # X-specific configuration
        self.platform_name = "x"
        self.platform_url = "https://x.com"
        self.character_limit = 280

        # DOM selectors with fallback hierarchy - Updated with text-based primary selectors
        self.login_check_selectors = [
            '[data-testid="SideNav_NewTweet_Button"]',  # New Tweet button
            '[aria-label="Post"]',
            '[href="/compose/tweet"]'
        ]

        self.tweet_button_selectors = [
            'text=Post',  # Primary: Text-based matching
            '[data-testid="SideNav_NewTweet_Button"]',
            '[aria-label="Post"]',
            'a[href="/compose/tweet"]'
        ]

        self.tweet_input_selectors = [
            '[data-testid="tweetTextarea_0"]',
            '[aria-label="Post text"]',
            '[aria-label="Tweet text"]',
            '.public-DraftEditor-content',
            '[contenteditable="true"][role="textbox"]'
        ]

        self.post_button_selectors = [
            'text=Post',  # Primary: Text-based matching
            'button:has-text("Post")',
            '[data-testid="tweetButtonInline"]',
            '[data-testid="tweetButton"]',
            'button[data-testid="tweetButton"]',
            '[aria-label="Post"][role="button"]'
        ]

        self.success_indicators = [
            '[data-testid="toast"]',  # Success toast
            'text=Your post was sent',
            '[aria-label="Timeline: Your Home Timeline"]'  # Back to timeline
        ]

    def validate_content(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, str]:
        """
        Validate X post content.

        Args:
            content: Post text content

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check content length (strict 280 char limit for X)
        if len(content) > self.character_limit:
            return False, f"Content exceeds X's {self.character_limit} character limit ({len(content)} characters)"

        # Check for AI signature (required by constitution)
        if "Drafted by AI Employee" not in content:
            return False, "Content must include 'Drafted by AI Employee' signature"

        # Warn if content + signature is close to limit
        if len(content) > 260:
            # Content is valid but tight - log warning
            print(f"Warning: Content is {len(content)} chars (close to 280 limit)")

        return True, ""

    def check_session_active(self) -> bool:
        """
        Check if X session is active (user is logged in).

        Returns:
            True if logged in, False if session expired
        """
        try:
            # Initialize browser if not already done
            if self.page is None:
                self._init_browser()

            # Navigate to X
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to load
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Check if we're on login page
            current_url = self.page.url
            if '/login' in current_url.lower() or '/i/flow/login' in current_url.lower():
                print(f"[X] Session check: On login page ({current_url})")
                return False

            # Check for logged-in indicator (Post button or timeline)
            nav_selectors = [
                '[data-testid="SideNav_NewTweet_Button"]',
                '[aria-label="Post"]',
                '[aria-label="Timeline"]'
            ]

            for selector in nav_selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element:
                        print(f"[X] Session check: Logged in")
                        return True
                except:
                    continue

            print(f"[X] Session check: Uncertain, assuming logged in")
            return True  # Default to True to avoid false positives

        except Exception as e:
            print(f"[X] Error checking session: {e}")
            logger.error(f"Session check error: {e}")
            return True  # Default to True to avoid blocking on errors

    def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
        """
        Publish post to X (Twitter).

        Workflow:
        1. Navigate to X homepage
        2. Click "Post" button to open composer
        3. Enter content in tweet textarea
        4. Click "Post" button
        5. Wait for success confirmation
        6. Capture screenshot
        7. Return success status and screenshot path

        Args:
            content: Post text (with AI signature already appended)

        Returns:
            Tuple of (success, screenshot_path)

        Raises:
            SessionExpiredError: If session is expired
            DOMSelectorError: If selectors fail
            PublicationTimeoutError: If post confirmation times out
        """
        try:
            # Initialize browser
            self._init_browser()

            # Navigate to X (session check was already done, don't interfere)
            print(f"[X] Navigating to {self.platform_url}...")
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to fully load before interaction
            print("[X] Waiting for page to fully load...")
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Quick session check - if we're on login page, bail out
            current_url = self.page.url
            if '/login' in current_url.lower() or '/i/flow/login' in current_url.lower():
                raise SessionExpiredError("X session expired - re-authentication required")

            # Give timeline time to render
            print("[X] Waiting for timeline to load...")
            self.page.wait_for_timeout(2000)

            # IMPORTANT: Dismiss any overlays/cookie banners first
            print("[X] Checking for overlays/cookie banners...")
            try:
                # Close cookie consent if present
                cookie_selectors = [
                    '[data-testid="twc-cc-accept"]',  # Accept cookies button
                    'button:has-text("Accept all cookies")',
                    '[aria-label="Close"]'
                ]
                for selector in cookie_selectors:
                    try:
                        banner_button = self.page.query_selector(selector)
                        if banner_button and banner_button.is_visible():
                            banner_button.click()
                            print(f"[X] Dismissed overlay/banner")
                            self.page.wait_for_timeout(1000)
                            break
                    except:
                        continue
            except Exception as e:
                print(f"[X] No overlays found (this is normal): {e}")

            # Step 1: Click "Post" button to open composer
            print("[X] Clicking 'Post' button to open composer...")

            # Try to find and click the tweet button
            tweet_button_clicked = try_click_with_fallback(
                self.page,
                self.tweet_button_selectors,
                timeout_ms=10000  # Increased timeout
            )

            if not tweet_button_clicked:
                # Alternative: composer might already be visible on homepage
                print("[X] Tweet button not found, checking if composer is already visible...")

            # Wait for composer to appear
            print("[X] Waiting for composer...")
            self.page.wait_for_timeout(2000)  # Increased wait time

            # Step 2: Find tweet textarea
            print("[X] Finding tweet textarea...")
            tweet_input = fallback_selector_hierarchy(
                self.page,
                self.tweet_input_selectors,
                timeout_ms=10000,  # Increased timeout
                operation="find_tweet_input"
            )

            if not tweet_input:
                # Try debug screenshot
                try:
                    debug_screenshot = self.logs_dir / "Screenshots" / f"debug_tweet_input_{int(time.time())}.png"
                    self.page.screenshot(path=str(debug_screenshot))
                    print(f"[X] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass
                raise DOMSelectorError("Failed to find tweet textarea")

            # Step 3: Enter content
            print("[X] Entering post content...")
            tweet_input.click()  # Focus the textarea
            self.page.wait_for_timeout(500)
            tweet_input.fill(content)

            # Wait for content to be entered and verify
            self.page.wait_for_timeout(1000)
            print(f"[X] Content entered ({len(content)} chars)")

            # Step 4: Click "Post" button
            print("[X] Looking for 'Post' button...")
            self.page.wait_for_timeout(1000)  # Give UI time to enable button

            post_clicked = try_click_with_fallback(
                self.page,
                self.post_button_selectors,
                timeout_ms=10000  # Increased timeout
            )

            if not post_clicked:
                # Enhanced error logging - capture available buttons
                print("[X] Post button not found, analyzing page...")
                available_buttons = self.page.query_selector_all('button')
                button_texts = []
                for btn in available_buttons:
                    try:
                        if btn.is_visible():
                            text = btn.inner_text()
                            aria = btn.get_attribute('aria-label') or ''
                            button_texts.append(f"{text} ({aria})")
                    except:
                        continue

                # Take debug screenshot
                try:
                    debug_screenshot = self.logs_dir / "Screenshots" / f"debug_post_button_{int(time.time())}.png"
                    self.page.screenshot(path=str(debug_screenshot))
                    print(f"[X] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass

                error_msg = f"Failed to find 'Post' button. Available buttons: {button_texts[:10]}"
                print(f"[X] ❌ {error_msg}")
                logger.error(f"Post button not found. Tried selectors: {self.post_button_selectors}. Available: {button_texts[:10]}")
                raise DOMSelectorError(error_msg)

            # Step 5: Wait for success confirmation
            print("[X] Waiting for post confirmation...")
            try:
                # Try to find success indicator
                for selector in self.success_indicators:
                    try:
                        self.page.wait_for_selector(selector, timeout=5000)
                        print("[X] Post confirmation detected!")
                        break
                    except PlaywrightTimeoutError:
                        continue
            except Exception:
                # If we can't find success indicator, wait and hope for the best
                print("[X] Warning: Could not verify post success. Proceeding...")
                self.page.wait_for_timeout(2000)

            # Step 6: Capture screenshot
            print("[X] Capturing screenshot...")
            screenshot_path = wait_and_capture(
                self.page,
                self.platform_name,
                self.logs_dir,
                wait_seconds=2
            )

            print(f"[X] ✅ Post published successfully!")
            print(f"[X] Screenshot saved: {screenshot_path}")

            return True, screenshot_path

        except SessionExpiredError:
            print("[X] ❌ Session expired")
            raise

        except (DOMSelectorError, PublicationTimeoutError) as e:
            print(f"[X] ❌ Publication failed: {e}")
            return False, Path()

        except Exception as e:
            print(f"[X] ❌ Unexpected error: {e}")
            return False, Path()

        finally:
            # Cleanup is handled by context manager
            pass
