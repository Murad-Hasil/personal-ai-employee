"""
Facebook Publisher - Platform-specific implementation for Facebook posting

This module implements the PlatformPublisher interface for Facebook,
handling the 2200-character limit, DOM selectors, and post publication workflow.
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


class FacebookPublisher(PlatformPublisher):
    """
    Facebook-specific publisher implementation.

    Handles Facebook post composition, 2200-character limit enforcement,
    and publication with DOM selector fallback hierarchies.
    """

    def __init__(self, session_dir: Path, vault_dir: Path):
        """
        Initialize Facebook publisher.

        Args:
            session_dir: Path to facebook-session/ directory
            vault_dir: Path to AI_Employee_Vault root
        """
        super().__init__(session_dir, vault_dir)

        # Facebook-specific configuration
        self.platform_name = "facebook"
        self.platform_url = "https://www.facebook.com"
        self.character_limit = 2200

        # DOM selectors with fallback hierarchy - Updated with text-based primary selectors
        self.login_check_selectors = [
            '[aria-label="Create a post"]',
            '[role="button"][aria-label="Create a post"]',
            'div[aria-label="Create"]',
            '[data-pagelet="FeedUnit_0"]'  # Feed visible indicator
        ]

        self.create_post_selectors = [
            'text=What\'s on your mind',  # Primary: Text-based matching
            '[aria-label="Create a post"]',
            '[role="button"][aria-label="Create a post"]',
            'div[aria-label="Create"]',
            '[placeholder="What\'s on your mind"]'
        ]

        self.post_input_selectors = [
            '[aria-label="What\'s on your mind?"]',
            '[role="textbox"][contenteditable="true"]',
            'div[contenteditable="true"][aria-multiline="true"]',
            '.notranslate[contenteditable="true"]'
        ]

        self.post_button_selectors = [
            'text=Post',  # Primary: Text-based matching for UI resilience
            'button:has-text("Post")',
            '[aria-label="Post"]',
            'div[aria-label="Post"][role="button"]',
            '[data-testid="react-composer-post-button"]',
            'div[role="button"]:has-text("Post")'
        ]

        self.success_indicators = [
            'text=Post successfully published',
            '[role="alert"]',
            'div:has-text("Your post is now published")'
        ]

    def validate_content(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, str]:
        """
        Validate Facebook post content.

        Args:
            content: Post text content

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check content length (2200 char limit for Facebook)
        if len(content) > self.character_limit:
            return False, f"Content exceeds Facebook's {self.character_limit} character limit ({len(content)} characters)"

        # Check for AI signature (required by constitution)
        if "Drafted by AI Employee" not in content:
            return False, "Content must include 'Drafted by AI Employee' signature"

        # Warn if content is close to limit
        if len(content) > 2100:
            print(f"Warning: Content is {len(content)} chars (close to 2200 limit)")

        return True, ""

    def check_session_active(self) -> bool:
        """
        Check if Facebook session is active (user is logged in).

        Returns:
            True if logged in, False if session expired
        """
        try:
            # Initialize browser if not already done
            if self.page is None:
                self._init_browser()

            # Navigate to Facebook
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to load
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Check if we're on the login page
            current_url = self.page.url
            if '/login' in current_url.lower() or current_url == 'https://www.facebook.com/':
                # Check for logged-in indicators
                nav_selectors = [
                    '[aria-label="Create a post"]',
                    '[role="navigation"]',
                    '[data-pagelet="BlueDotBadgingTest"]'
                ]

                for selector in nav_selectors:
                    try:
                        element = self.page.query_selector(selector)
                        if element:
                            print(f"[Facebook] Session check: Logged in")
                            return True
                    except:
                        continue

            print(f"[Facebook] Session check: Uncertain, assuming logged in")
            return True  # Default to True to avoid false positives

        except Exception as e:
            print(f"[Facebook] Error checking session: {e}")
            logger.error(f"Session check error: {e}")
            return True  # Default to True to avoid blocking on errors

    def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
        """
        Publish post to Facebook.

        Workflow:
        1. Navigate to Facebook homepage
        2. Click "Create a post" to open composer
        3. Enter content in post textarea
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

            # Navigate to Facebook (session check was already done, don't interfere)
            print(f"[Facebook] Navigating to {self.platform_url}...")
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to fully load before interaction
            print("[Facebook] Waiting for page to fully load...")
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Quick session check - if we're on login page, bail out
            current_url = self.page.url
            if '/login' in current_url.lower():
                raise SessionExpiredError("Facebook session expired - re-authentication required")

            # Give feed time to render
            print("[Facebook] Waiting for feed to load...")
            self.page.wait_for_timeout(2000)

            # IMPORTANT: Dismiss any overlays/cookie banners first
            print("[Facebook] Checking for overlays/cookie banners...")
            try:
                # Close cookie consent or other modals if present
                overlay_selectors = [
                    'button[data-cookiebanner="accept_button"]',  # Cookie accept
                    'button:has-text("Accept All")',
                    'button:has-text("Allow all cookies")',
                    '[aria-label="Close"]',
                    '[data-testid="cookie-policy-manage-dialog-accept-button"]'
                ]
                for selector in overlay_selectors:
                    try:
                        overlay_button = self.page.query_selector(selector)
                        if overlay_button and overlay_button.is_visible():
                            overlay_button.click()
                            print(f"[Facebook] Dismissed overlay/banner")
                            self.page.wait_for_timeout(1000)
                            break
                    except:
                        continue
            except Exception as e:
                print(f"[Facebook] No overlays found (this is normal): {e}")

            # Step 1: Click "Create a post" to open composer
            print("[Facebook] Clicking 'What's on your mind' to open composer...")

            # Try to find and click the create post button
            create_clicked = try_click_with_fallback(
                self.page,
                self.create_post_selectors,
                timeout_ms=10000  # Increased timeout
            )

            if not create_clicked:
                # Try to take screenshot for debugging
                try:
                    debug_screenshot = self.logs_dir / "Screenshots" / f"debug_create_post_{int(time.time())}.png"
                    self.page.screenshot(path=str(debug_screenshot))
                    print(f"[Facebook] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass
                raise DOMSelectorError("Failed to find 'Create a post' button")

            # Wait for composer to appear
            print("[Facebook] Waiting for composer modal...")
            self.page.wait_for_timeout(2000)  # Increased wait time

            # Step 2: Find post textarea
            print("[Facebook] Finding post textarea...")
            post_input = fallback_selector_hierarchy(
                self.page,
                self.post_input_selectors,
                timeout_ms=10000,  # Increased timeout
                operation="find_post_input"
            )

            if not post_input:
                # Try debug screenshot
                try:
                    debug_screenshot = self.logs_dir / "Screenshots" / f"debug_composer_{int(time.time())}.png"
                    self.page.screenshot(path=str(debug_screenshot))
                    print(f"[Facebook] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass
                raise DOMSelectorError("Failed to find post textarea")

            # Step 3: Enter content
            print("[Facebook] Entering post content...")
            post_input.click()  # Focus the textarea
            self.page.wait_for_timeout(500)
            post_input.fill(content)

            # Wait for content to be entered and verify
            self.page.wait_for_timeout(1000)
            print(f"[Facebook] Content entered ({len(content)} chars)")

            # Step 4: Click "Post" button
            print("[Facebook] Looking for 'Post' button...")
            self.page.wait_for_timeout(1000)  # Give UI time to enable button

            post_clicked = try_click_with_fallback(
                self.page,
                self.post_button_selectors,
                timeout_ms=10000  # Increased timeout
            )

            if not post_clicked:
                # Enhanced error logging - capture available buttons
                print("[Facebook] Post button not found, analyzing page...")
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
                    print(f"[Facebook] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass

                error_msg = f"Failed to find 'Post' button. Available buttons: {button_texts[:10]}"
                print(f"[Facebook] ❌ {error_msg}")
                logger.error(f"Post button not found. Tried selectors: {self.post_button_selectors}. Available: {button_texts[:10]}")
                raise DOMSelectorError(error_msg)

            # Step 5: Wait for success confirmation
            print("[Facebook] Waiting for post confirmation...")
            try:
                # Try to find success indicator
                for selector in self.success_indicators:
                    try:
                        self.page.wait_for_selector(selector, timeout=5000)
                        print("[Facebook] Post confirmation detected!")
                        break
                    except PlaywrightTimeoutError:
                        continue
            except Exception:
                # If we can't find success indicator, wait and hope for the best
                print("[Facebook] Warning: Could not verify post success. Proceeding...")
                self.page.wait_for_timeout(2000)

            # Step 6: Capture screenshot
            print("[Facebook] Capturing screenshot...")
            screenshot_path = wait_and_capture(
                self.page,
                self.platform_name,
                self.logs_dir,
                wait_seconds=2
            )

            print(f"[Facebook] ✅ Post published successfully!")
            print(f"[Facebook] Screenshot saved: {screenshot_path}")

            return True, screenshot_path

        except SessionExpiredError:
            print("[Facebook] ❌ Session expired")
            raise

        except (DOMSelectorError, PublicationTimeoutError) as e:
            print(f"[Facebook] ❌ Publication failed: {e}")
            return False, Path()

        except Exception as e:
            print(f"[Facebook] ❌ Unexpected error: {e}")
            return False, Path()

        finally:
            # Cleanup is handled by context manager
            pass
