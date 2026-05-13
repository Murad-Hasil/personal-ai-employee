"""
Base Platform Publisher - Abstract interface for social media platform publishers

This module defines the abstract base class that all platform-specific publishers
(LinkedIn, X, Facebook, Instagram) must implement.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Tuple
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page


class PlatformPublisher(ABC):
    """
    Abstract base class for platform-specific social media publishers.

    Each platform (LinkedIn, X, Facebook, Instagram) implements this interface
    to provide consistent publishing capabilities with platform-specific logic.
    """

    def __init__(self, session_dir: Path, vault_dir: Path):
        """
        Initialize platform publisher.

        Args:
            session_dir: Path to platform-specific browser session directory
            vault_dir: Path to AI_Employee_Vault root directory
        """
        self.session_dir = session_dir
        self.vault_dir = vault_dir
        self.logs_dir = vault_dir / "Logs"

        # Platform-specific properties (set by subclasses)
        self.platform_name: str = ""
        self.platform_url: str = ""
        self.character_limit: int = 0

        # Playwright objects (initialized on demand)
        self.playwright = None
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.page: Page = None

    def _init_browser(self, headless: bool = False) -> None:
        """
        Initialize Playwright browser with persistent context.

        Args:
            headless: Run browser in headless mode (default: False for improved session stability)
        """
        if self.playwright is None:
            self.playwright = sync_playwright().start()

        if self.context is None:
            # Launch browser with persistent context (saves session cookies)
            self.context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.session_dir),
                headless=headless,
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-dev-shm-usage'
                ]
            )
            # Note: browser object is not needed when using launch_persistent_context

        if self.page is None:
            self.page = self.context.new_page()

    def _cleanup_browser(self) -> None:
        """Clean up Playwright resources."""
        if self.page:
            self.page.close()
            self.page = None

        if self.context:
            self.context.close()
            self.context = None
            # Note: browser is closed automatically with persistent context

        if self.playwright:
            self.playwright.stop()
            self.playwright = None

    @abstractmethod
    def validate_content(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, str]:
        """
        Validate post content meets platform requirements.

        Args:
            content: Post text content
            image_path: Optional path to image file to attach

        Returns:
            Tuple of (is_valid, error_message)
            - is_valid: True if valid, False otherwise
            - error_message: Empty string if valid, otherwise describes validation failure
        """
        pass

    @abstractmethod
    def check_session_active(self) -> bool:
        """
        Pre-flight check: Verify user is logged in before attempting to post.

        Returns:
            True if logged in (post composer visible), False if session expired
        """
        pass

    @abstractmethod
    def publish_post(self, content: str, image_path: Optional[Path] = None) -> Tuple[bool, Path]:
        """
        Execute post publication workflow.

        Workflow:
        1. Navigate to platform homepage
        2. Locate post composer input
        3. Enter content (content already includes AI signature)
        4. Optionally attach image if image_path is provided
        5. Click publish/post button
        6. Wait for post-publish confirmation
        7. Capture screenshot of published post
        8. Save screenshot to /Logs/Screenshots/

        Args:
            content: Post text content (with AI signature already appended)
            image_path: Optional path to image file to attach to post

        Returns:
            Tuple of (success, screenshot_path)
            - success: True if published successfully, False otherwise
            - screenshot_path: Path to saved screenshot (empty Path if failed)

        Raises:
            SessionExpiredError: If check_session_active() returns False
            DOMSelectorError: If all fallback selectors fail
            PublicationTimeoutError: If post confirmation not detected within timeout
        """
        pass

    def __enter__(self):
        """Context manager entry - initialize browser."""
        self._init_browser()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup browser."""
        self._cleanup_browser()


# Custom exceptions for platform publishers
class SessionExpiredError(Exception):
    """Raised when platform session has expired and re-authentication is required."""
    pass


class DOMSelectorError(Exception):
    """Raised when all fallback DOM selectors fail to find required elements."""
    pass


class PublicationTimeoutError(Exception):
    """Raised when post publication confirmation is not detected within timeout."""
    pass
