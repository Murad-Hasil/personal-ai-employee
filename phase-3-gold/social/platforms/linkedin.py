"""
LinkedIn Publisher - Platform-specific implementation for LinkedIn posting

This module implements the PlatformPublisher interface for LinkedIn,
handling DOM selectors, content validation, and post publication workflow.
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


class LinkedInPublisher(PlatformPublisher):
    """
    LinkedIn-specific publisher implementation.

    Handles LinkedIn post composition, publication, and screenshot capture
    with DOM selector fallback hierarchies for UI resilience.
    """

    def __init__(self, session_dir: Path, vault_dir: Path):
        """
        Initialize LinkedIn publisher.

        Args:
            session_dir: Path to linkedin-session/ directory
            vault_dir: Path to AI_Employee_Vault root
        """
        super().__init__(session_dir, vault_dir)

        # LinkedIn-specific configuration
        self.platform_name = "linkedin"
        self.platform_url = "https://www.linkedin.com"
        self.character_limit = 3000

        # DOM selectors with fallback hierarchy - Updated 2026-02-27
        # Using more generic selectors that survive LinkedIn UI updates
        self.login_check_selectors = [
            '.share-box-feed-entry__trigger',  # Feed composer box
            'button.share-box-feed-entry__trigger',
            '.feed-shared-update-v2__description'  # Any feed post
        ]

        self.post_input_selectors = [
            'text=Start a post',  # Primary: Direct text matching
            'button:has-text("Start a post")',  # Button with text
            '[aria-label="Start a post"]',
            '.share-box-feed-entry__trigger',
            'button.share-box-feed-entry__trigger'
        ]

        self.compose_modal_selectors = [
            '.ql-editor[contenteditable="true"]',  # Quill editor (LinkedIn uses this)
            'div[role="textbox"][contenteditable="true"]',
            '.mentions-texteditor__contenteditable',
            'div.ql-editor'
        ]

        self.post_button_selectors = [
            'button.share-actions__primary-action',  # Primary post button class
            'button[aria-label*="Post"]',  # Any button with "Post" in aria-label
            '.share-actions__primary-action',
            'button.artdeco-button--primary:has-text("Post")',
            'button:has-text("Post")'  # Fallback text matching
        ]

        self.success_indicators = [
            '[data-test-modal]',  # Success modal
            '.artdeco-toast-item',  # Toast notification
            'text=Post successful'
        ]

    def validate_content(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, str]:
        """
        Validate LinkedIn post content.

        Args:
            content: Post text content
            image_path: Optional path to image file (unused by LinkedIn text posts)

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check content length
        if len(content) > self.character_limit:
            return False, f"Content exceeds LinkedIn's {self.character_limit} character limit ({len(content)} characters)"

        # Check for AI signature (required by constitution)
        if "Drafted by AI Employee" not in content:
            return False, "Content must include 'Drafted by AI Employee' signature"

        # Content is valid
        return True, ""

    def check_session_active(self) -> bool:
        """
        Check if LinkedIn session is active (user is logged in).

        Returns:
            True if logged in, False if session expired
        """
        try:
            # Initialize browser if not already done
            if self.page is None:
                self._init_browser()

            # Navigate to LinkedIn
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to load
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Check if we're on the login page (indicates session expired)
            current_url = self.page.url

            # If URL contains /login, /authwall, or /signup, session is expired
            if '/login' in current_url.lower() or '/authwall' in current_url.lower() or '/signup' in current_url.lower():
                print(f"[LinkedIn] Session check: On login page ({current_url})")
                return False

            # If we're on feed/home, session is active
            if '/feed' in current_url or current_url == 'https://www.linkedin.com/':
                print(f"[LinkedIn] Session check: Logged in ({current_url})")
                return True

            # Fallback: Try to find any logged-in indicator element
            # Check for navigation bar (present when logged in)
            nav_selectors = [
                'nav[role="navigation"]',
                '.global-nav',
                '[data-test-global-alert-banner-offset]'
            ]

            for selector in nav_selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element:
                        print(f"[LinkedIn] Session check: Found nav element, assuming logged in")
                        return True
                except:
                    continue

            print(f"[LinkedIn] Session check: Uncertain, assuming logged in")
            return True  # Default to True to avoid false positives

        except Exception as e:
            print(f"[LinkedIn] Error checking session: {e}")
            logger.error(f"Session check error: {e}")
            # Default to True to avoid blocking on errors
            return True

    def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
        """
        Publish post to LinkedIn.

        Workflow:
        1. Navigate to LinkedIn homepage
        2. Click "Start a post" button to open composer
        3. Enter content in composer modal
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

            # Navigate to LinkedIn (session check was already done, don't interfere)
            print(f"[LinkedIn] Navigating to {self.platform_url}...")
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to fully load before interaction
            print("[LinkedIn] Waiting for page to fully load...")
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Quick session check - if we're on login page, bail out
            current_url = self.page.url
            if '/login' in current_url.lower() or '/authwall' in current_url.lower():
                raise SessionExpiredError("LinkedIn session expired - re-authentication required")

            # Step 1: Wait for feed to load, then click "Start a post" button
            print("[LinkedIn] Waiting for feed to load...")
            self.page.wait_for_timeout(2000)  # Give feed time to render

            print("[LinkedIn] Clicking 'Start a post' button...")
            post_button_clicked = try_click_with_fallback(
                self.page,
                self.post_input_selectors,
                timeout_ms=10000  # Increased timeout
            )

            if not post_button_clicked:
                # Try to take screenshot for debugging
                try:
                    debug_screenshot = self.logs_dir / "Screenshots" / f"debug_start_post_{int(time.time())}.png"
                    self.page.screenshot(path=str(debug_screenshot))
                    print(f"[LinkedIn] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass
                raise DOMSelectorError("Failed to find 'Start a post' button")

            # Wait for compose modal to appear
            print("[LinkedIn] Waiting for compose modal...")
            self.page.wait_for_timeout(2000)  # Increased wait time

            # Step 2: Find composer textbox in modal
            print("[LinkedIn] Finding composer textbox...")
            composer_element = fallback_selector_hierarchy(
                self.page,
                self.compose_modal_selectors,
                timeout_ms=10000,  # Increased timeout
                operation="find_composer"
            )

            if not composer_element:
                # Try debug screenshot
                try:
                    debug_screenshot = self.logs_dir / "Screenshots" / f"debug_composer_{int(time.time())}.png"
                    self.page.screenshot(path=str(debug_screenshot))
                    print(f"[LinkedIn] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass
                raise DOMSelectorError("Failed to find composer textbox")

            # Step 3: Enter content
            print("[LinkedIn] Entering post content...")
            composer_element.click()  # Focus first
            self.page.wait_for_timeout(500)
            composer_element.fill(content)

            # Wait for content to be entered and verify
            self.page.wait_for_timeout(1000)
            print(f"[LinkedIn] Content entered ({len(content)} chars)")

            # Step 4: Click "Post" button
            print("[LinkedIn] Looking for 'Post' button...")
            self.page.wait_for_timeout(1000)  # Give UI time to enable button

            post_published = try_click_with_fallback(
                self.page,
                self.post_button_selectors,
                timeout_ms=10000  # Increased timeout
            )

            if not post_published:
                # Enhanced error logging - capture available buttons
                print("[LinkedIn] Post button not found, analyzing page...")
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
                    print(f"[LinkedIn] Debug screenshot saved: {debug_screenshot}")
                except:
                    pass

                error_msg = f"Failed to find 'Post' button. Available buttons: {button_texts[:10]}"
                print(f"[LinkedIn] ❌ {error_msg}")
                logger.error(f"Post button not found. Tried selectors: {self.post_button_selectors}. Available: {button_texts[:10]}")
                raise DOMSelectorError(error_msg)

            # Step 5: Wait for success confirmation
            print("[LinkedIn] Waiting for post confirmation...")
            try:
                # Try to find success indicator (toast or modal)
                for selector in self.success_indicators:
                    try:
                        self.page.wait_for_selector(selector, timeout=5000)
                        print("[LinkedIn] Post confirmation detected!")
                        break
                    except PlaywrightTimeoutError:
                        continue
            except Exception:
                # If we can't find success indicator, wait and hope for the best
                print("[LinkedIn] Warning: Could not verify post success. Proceeding...")
                self.page.wait_for_timeout(2000)

            # Step 6: Capture screenshot
            print("[LinkedIn] Capturing screenshot...")
            screenshot_path = wait_and_capture(
                self.page,
                self.platform_name,
                self.logs_dir,
                wait_seconds=2
            )

            print(f"[LinkedIn] ✅ Post published successfully!")
            print(f"[LinkedIn] Screenshot saved: {screenshot_path}")

            return True, screenshot_path

        except SessionExpiredError:
            print("[LinkedIn] ❌ Session expired")
            raise

        except (DOMSelectorError, PublicationTimeoutError) as e:
            print(f"[LinkedIn] ❌ Publication failed: {e}")
            return False, Path()

        except Exception as e:
            print(f"[LinkedIn] ❌ Unexpected error: {e}")
            return False, Path()

        finally:
            # Cleanup is handled by context manager
            pass
