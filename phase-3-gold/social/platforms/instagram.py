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
from typing import Tuple

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from platforms.base import PlatformPublisher, SessionExpiredError, DOMSelectorError, PublicationTimeoutError
from utils.screenshot import wait_and_capture
from utils.selectors import fallback_selector_hierarchy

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

        # DOM selectors with fallback hierarchy - Updated with text-based selectors
        self.login_check_selectors = [
            'text=New post',  # Primary: Text-based matching
            '[aria-label="New post"]',
            'svg[aria-label="New post"]',
            '[href="#"]',  # Profile link
            'div[role="menuitem"]'
        ]

        # Additional selectors for future image upload support
        self.new_post_selectors = [
            'text=New post',
            '[aria-label="New post"]',
            'svg[aria-label="New post"]',
            'a[href="#"]'
        ]

    def validate_content(self, content: str) -> Tuple[bool, str]:
        """
        Validate Instagram post content.

        Instagram web requires images, so text-only posts are rejected.

        Args:
            content: Post text content

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Instagram web interface does not support text-only posts
        return False, (
            "Instagram web interface requires images for posts. "
            "Text-only posts are not supported. "
            "Please use Instagram mobile app or attach an image to your post."
        )

    def check_session_active(self) -> bool:
        """
        Check if Instagram session is active (user is logged in).

        Returns:
            True if logged in, False if session expired
        """
        try:
            # Initialize browser if not already done
            if self.page is None:
                self._init_browser()

            # Navigate to Instagram
            self.page.goto(self.platform_url, wait_until='networkidle')

            # Wait for page to load
            self.page.wait_for_load_state('domcontentloaded', timeout=10000)

            # Check if we're on login page
            current_url = self.page.url
            if '/accounts/login' in current_url.lower():
                print(f"[Instagram] Session check: On login page ({current_url})")
                return False

            # Check for logged-in indicator (New post button or feed)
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
            return True  # Default to True to avoid false positives

        except Exception as e:
            print(f"[Instagram] Error checking session: {e}")
            logger.error(f"Session check error: {e}")
            return True  # Default to True to avoid blocking on errors

    def publish_post(self, content: str) -> Tuple[bool, Path]:
        """
        Publish post to Instagram.

        NOTE: This method will always fail for text-only posts because
        Instagram web interface requires images.

        Args:
            content: Post text (with AI signature already appended)

        Returns:
            Tuple of (success, screenshot_path)

        Raises:
            DOMSelectorError: Always raised for text-only posts
        """
        # Instagram web does not support text-only posts
        raise DOMSelectorError(
            "Instagram web interface requires images for posts. "
            "Text-only posts are not supported. "
            "Please use Instagram mobile app or attach an image to your post."
        )
