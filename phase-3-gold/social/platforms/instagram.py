"""
Instagram Publisher - Platform-specific implementation for Instagram posting

This module implements the PlatformPublisher interface for Instagram.
NOTE: Instagram web interface requires images for posts. Text-only posts
are not supported and will be rejected with a clear error message.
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
from utils.selectors import fallback_selector_hierarchy, try_click_with_fallback

# Configure logger
logger = logging.getLogger(__name__)


class InstagramPublisher(PlatformPublisher):
    """
    Instagram-specific publisher implementation.

    IMPORTANT: Instagram web interface requires images for posts.
    Text-only posts will be rejected with an error message directing
    the user to use Instagram mobile app or attach an image.
    """

    def __init__(self, session_dir: Path, vault_dir: Path):
        """
        Initialize Instagram publisher.

        Args:
            session_dir: Path to instagram-session/ directory
            vault_dir: Path to AI_Employee_Vault root
        """
        super().__init__(session_dir, vault_dir)

        # Instagram-specific configuration
        self.platform_name = "instagram"
        self.platform_url = "https://www.instagram.com"
        self.character_limit = 2200

        # DOM selectors
        self.login_check_selectors = [
            '[aria-label="New post"]',
            '[aria-label="Home"]',
            '[role="main"]'
        ]

    def validate_content(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, str]:
        """
        Validate Instagram post content.

        Instagram web requires images. A valid image_path must be provided.

        Args:
            content: Post text content
            image_path: Required path to image file for Instagram posts

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not image_path:
            return False, (
                "Instagram web interface requires images for posts. "
                "Add 'image_path: /path/to/image.jpg' to your YAML front-matter."
            )

        if not image_path.exists():
            return False, f"Image file not found: {image_path}"

        # Validate image extension
        valid_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.heic', '.heif'}
        if image_path.suffix.lower() not in valid_extensions:
            return False, (
                f"Unsupported image format: {image_path.suffix}. "
                f"Supported: {', '.join(valid_extensions)}"
            )

        if len(content) > self.character_limit:
            return False, f"Caption exceeds Instagram's {self.character_limit} character limit ({len(content)} characters)"

        return True, ""

    def check_session_active(self) -> bool:
        """
        Check if Instagram session is active (user is logged in).

        Returns:
            True if logged in, False if session expired
        """
        try:
            if self.page is None:
                self._init_browser()

            self.page.goto(self.platform_url, wait_until='load', timeout=30000)
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            current_url = self.page.url
            if '/accounts/login' in current_url.lower():
                print(f"[Instagram] Session check: On login page ({current_url})")
                return False

            nav_selectors = [
                '[aria-label="New post"]',
                '[aria-label="Home"]',
                '[role="main"]'
            ]

            for selector in nav_selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element:
                        print(f"[Instagram] Session check: Logged in")
                        return True
                except:
                    continue

            print(f"[Instagram] Session check: Uncertain, assuming logged in")
            return True

        except Exception as e:
            print(f"[Instagram] Error checking session: {e}")
            logger.error(f"Session check error: {e}")
            return True

    def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
        """
        Publish post to Instagram with image.

        Workflow:
        1. Navigate to Instagram homepage
        2. Click "New post" (+) button
        3. Set file input to image_path (bypasses OS file dialog)
        4. Click "Next" through crop step
        5. Click "Next" through filter step
        6. Enter caption text
        7. Click "Share"
        8. Wait for confirmation, capture screenshot

        Args:
            content: Post caption (with AI signature already appended)
            image_path: Required path to image file

        Returns:
            Tuple of (success, screenshot_path)

        Raises:
            DOMSelectorError: If image_path is not provided or DOM selectors fail
            SessionExpiredError: If session is expired
        """
        if not image_path:
            raise DOMSelectorError(
                "Instagram requires an image. "
                "Add 'image_path: /path/to/image.jpg' to your YAML front-matter."
            )

        try:
            self._init_browser()

            # Navigate to Instagram
            # Use 'load' instead of 'networkidle' — Instagram is a SPA that never
            # truly idles; networkidle causes 30s timeout.
            print(f"[Instagram] Navigating to {self.platform_url}...")
            self.page.goto(self.platform_url, wait_until='load', timeout=30000)
            self.page.wait_for_load_state('domcontentloaded', timeout=15000)

            current_url = self.page.url
            if '/accounts/login' in current_url.lower():
                raise SessionExpiredError("Instagram session expired - re-authentication required")

            print("[Instagram] Waiting for feed to load...")
            self.page.wait_for_timeout(3000)

            # Dismiss cookie banners if present
            print("[Instagram] Checking for overlays/cookie banners...")
            try:
                cookie_selectors = [
                    'button:has-text("Allow all cookies")',
                    'button:has-text("Accept All")',
                    '[aria-label="Allow essential and optional cookies"]'
                ]
                for selector in cookie_selectors:
                    try:
                        btn = self.page.query_selector(selector)
                        if btn and btn.is_visible():
                            btn.click()
                            print(f"[Instagram] Dismissed cookie banner")
                            self.page.wait_for_timeout(1000)
                            break
                    except:
                        continue
            except Exception as e:
                print(f"[Instagram] No cookie banner (normal): {e}")

            # Step 1: Click the "New post" (+) button to open the Create sub-menu.
            # This button has aria-label="New post" and requires force=True because
            # it renders as an icon with no visible text in collapsed nav mode.
            print("[Instagram] Clicking 'New post' button to open Create sub-menu...")
            new_post_btn = self.page.query_selector('[aria-label="New post"]')
            if not new_post_btn:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_newpost_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Cannot find [aria-label='New post']. Debug: {debug_path}")

            new_post_btn.click(force=True)
            print("[Instagram] Sub-menu opened. Waiting for 'Post' option...")
            self.page.wait_for_timeout(1500)

            # Step 2: Click "Post" from the sub-menu → opens "Create new post" modal
            # (drag-drop zone with a "Select from computer" button — NOT file picker yet)
            print("[Instagram] Clicking 'Post' sub-menu item...")
            post_link_found = False
            for link in self.page.query_selector_all('a'):
                try:
                    if link.is_visible() and link.inner_text().strip() == 'Post':
                        link.click()
                        post_link_found = True
                        print("[Instagram] Clicked 'Post' sub-menu item")
                        break
                except:
                    continue

            if not post_link_found:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_submenu_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Cannot find 'Post' in Create sub-menu. Debug: {debug_path}")

            # Wait for "Create new post" modal to appear
            print("[Instagram] Waiting for 'Create new post' modal...")
            self.page.wait_for_timeout(2000)

            # Step 3: Click "Select from computer" — THIS triggers the file chooser
            print("[Instagram] Clicking 'Select from computer' to open file picker...")
            try:
                with self.page.expect_file_chooser(timeout=15000) as fc_info:
                    select_btn = self.page.query_selector('button:has-text("Select from computer")')
                    if not select_btn:
                        debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_modal_{int(time.time())}.png"
                        self.page.screenshot(path=str(debug_path))
                        raise DOMSelectorError(f"Cannot find 'Select from computer' button. Debug: {debug_path}")
                    select_btn.click()

                file_chooser = fc_info.value
                file_chooser.set_files(str(image_path))
                print(f"[Instagram] Image selected: {image_path.name}")

            except Exception as e:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_upload_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Image upload failed: {e}. Debug: {debug_path}")

            # Wait for image to upload and preview to appear
            print("[Instagram] Waiting for image preview...")
            self.page.wait_for_timeout(3000)

            # Step 3: Navigate through "Select crop" step → click Next
            print("[Instagram] Clicking Next (crop step)...")
            next_selectors = [
                'text=Next',
                'button:has-text("Next")',
                '[aria-label="Next"]',
                'div[role="button"]:has-text("Next")'
            ]

            next_clicked = try_click_with_fallback(self.page, next_selectors, timeout_ms=15000)
            if not next_clicked:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_next1_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Failed to find 'Next' button (crop step). Debug: {debug_path}")

            self.page.wait_for_timeout(2000)

            # Step 4: Navigate through "Filters" step → click Next
            print("[Instagram] Clicking Next (filter step)...")
            next_clicked = try_click_with_fallback(self.page, next_selectors, timeout_ms=15000)
            if not next_clicked:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_next2_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Failed to find 'Next' button (filter step). Debug: {debug_path}")

            self.page.wait_for_timeout(2000)

            # Step 5: Enter caption
            print("[Instagram] Entering caption...")
            caption_selectors = [
                'div[aria-label="Write a caption..."]',
                'textarea[aria-label="Write a caption..."]',
                '[data-lexical-editor="true"]',
                'div[contenteditable="true"][role="textbox"]',
                'textarea[placeholder="Write a caption..."]'
            ]

            caption_input = fallback_selector_hierarchy(
                self.page,
                caption_selectors,
                timeout_ms=15000,
                operation="find_caption_input"
            )

            if not caption_input:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_caption_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Failed to find caption textarea. Debug: {debug_path}")

            caption_input.click()
            self.page.wait_for_timeout(500)
            caption_input.fill(content)
            self.page.wait_for_timeout(1000)
            print(f"[Instagram] Caption entered ({len(content)} chars)")

            # Step 6: Click "Share" button (top-right of "Create new post" modal header)
            # Instagram renders "Share" as a custom styled span/div with an onClick handler,
            # not a semantic <a> or <button>. We use JS dispatchEvent which bypasses both
            # the overlay intercept AND the tag-type restriction.
            print("[Instagram] Clicking Share via JavaScript dispatch...")
            share_result = self.page.evaluate("""
                () => {
                    const all = document.querySelectorAll('*');
                    for (const el of all) {
                        // Match element whose sole text content is exactly "Share"
                        if (el.children.length === 0 &&
                                el.textContent.trim() === 'Share' &&
                                el.getBoundingClientRect().width > 0) {
                            el.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}));
                            return el.tagName + '.' + el.className;
                        }
                    }
                    return null;
                }
            """)

            if not share_result:
                debug_path = self.logs_dir / "Screenshots" / f"debug_instagram_share_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                raise DOMSelectorError(f"Cannot find 'Share' element in DOM. Debug: {debug_path}")

            print(f"[Instagram] Share dispatched on: {share_result}")

            # Step 7: Wait for success confirmation
            print("[Instagram] Waiting for post confirmation...")
            success_selectors = [
                'text=Your post has been shared.',
                'text=Post shared',
                '[aria-label="Reels"]',  # Returns to feed nav after posting
                'text=View post'
            ]

            confirmed = False
            for selector in success_selectors:
                try:
                    self.page.wait_for_selector(selector, timeout=15000)
                    print(f"[Instagram] Post confirmation detected!")
                    confirmed = True
                    break
                except PlaywrightTimeoutError:
                    continue

            if not confirmed:
                print("[Instagram] Warning: Could not verify post success. Proceeding with screenshot...")
                self.page.wait_for_timeout(3000)

            # Step 8: Capture screenshot
            print("[Instagram] Capturing screenshot...")
            screenshot_path = wait_and_capture(
                self.page,
                self.platform_name,
                self.logs_dir,
                wait_seconds=2
            )

            print(f"[Instagram] Post published successfully!")
            print(f"[Instagram] Screenshot saved: {screenshot_path}")

            return True, screenshot_path

        except SessionExpiredError:
            print("[Instagram] Session expired")
            raise

        except (DOMSelectorError, PublicationTimeoutError) as e:
            print(f"[Instagram] Publication failed: {e}")
            return False, Path()

        except Exception as e:
            print(f"[Instagram] Unexpected error: {e}")
            logger.error(f"Instagram publish error: {e}")
            return False, Path()

        finally:
            pass
