#!/usr/bin/env python3
"""
Social Media Executor - Main sentinel for automated social media posting

This script monitors the /Approved/ directory for social media post files,
validates them, checks for duplicates, publishes to the specified platform(s),
and handles post-publication workflows (screenshot, file movement, logging).

Usage:
    python social_executor.py --vault-path /path/to/AI_Employee_Vault

The executor implements the Ralph Wiggum autonomous loop:
1. Watch: Monitor /Approved/ for new SOCIAL_*.md files
2. Read: Parse YAML front-matter and extract metadata
3. Decide: Validate, check duplicates, select platform publisher
4. Act: Publish post via platform publisher
5. Write: Update metadata, move to /Done/, log results
6. Loop: Continue monitoring
"""

import sys
import time
import logging
import argparse
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.post_parser import parse_yaml_frontmatter, validate_post_file, update_post_metadata, get_post_content
from utils.deduplicator import hash_content, check_duplicate, log_publication
from platforms.linkedin import LinkedInPublisher
from platforms.base import SessionExpiredError, DOMSelectorError, PublicationTimeoutError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class SocialMediaEventHandler(FileSystemEventHandler):
    """
    File system event handler for social media post approval workflow.

    Monitors /Approved/ directory and triggers publication when new
    SOCIAL_*.md files are created.
    """

    def __init__(self, vault_dir: Path):
        """
        Initialize event handler.

        Args:
            vault_dir: Path to AI_Employee_Vault root directory
        """
        self.vault_dir = vault_dir
        self.approved_dir = vault_dir / "Approved"
        self.done_dir = vault_dir / "Done"
        self.needs_action_dir = vault_dir / "Needs_Action"
        self.logs_dir = vault_dir / "Logs"

        self.executor_log = self.logs_dir / "social-executor.log"
        self.published_log = self.logs_dir / "social-published.log"

        # Platform publishers (initialized on-demand)
        self.publishers = {}

    def log_to_file(self, message: str, level: str = "INFO"):
        """Append message to social-executor.log."""
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] {level}: {message}\n"

        with open(self.executor_log, 'a', encoding='utf-8') as f:
            f.write(log_entry)

    def get_publisher(self, platform: str):
        """
        Get or create platform publisher instance.

        Args:
            platform: Platform name ('linkedin', 'x', 'facebook', 'instagram')

        Returns:
            PlatformPublisher instance
        """
        if platform not in self.publishers:
            # Initialize publisher based on platform
            social_dir = Path(__file__).parent
            session_dir = social_dir / f"{platform}-session"

            if platform == 'linkedin':
                self.publishers[platform] = LinkedInPublisher(session_dir, self.vault_dir)
            elif platform == 'x':
                from platforms.x_twitter import XPublisher
                self.publishers[platform] = XPublisher(session_dir, self.vault_dir)
            elif platform == 'facebook':
                from platforms.facebook import FacebookPublisher
                self.publishers[platform] = FacebookPublisher(session_dir, self.vault_dir)
            elif platform == 'instagram':
                from platforms.instagram import InstagramPublisher
                self.publishers[platform] = InstagramPublisher(session_dir, self.vault_dir)
            else:
                # Unknown platform
                raise NotImplementedError(f"Platform '{platform}' not yet implemented")

        return self.publishers[platform]

    def handle_publication(self, file_path: Path):
        """
        Handle publication workflow for an approved post file.

        Workflow:
        1. Validate file structure
        2. Parse YAML metadata
        3. Check for duplicates
        4. Select platform publisher
        5. Publish post
        6. Update metadata
        7. Move to /Done/ or handle errors

        Args:
            file_path: Path to approved post file
        """
        logger.info(f"Processing approved post: {file_path.name}")
        self.log_to_file(f"Processing: {file_path.name}")

        try:
            # Step 1: Validate file
            is_valid, error_msg = validate_post_file(file_path)
            if not is_valid:
                logger.error(f"Validation failed: {error_msg}")
                self.log_to_file(f"VALIDATION ERROR: {error_msg}", "ERROR")
                return

            # Step 2: Parse metadata
            metadata = parse_yaml_frontmatter(file_path)
            platform = metadata.get('platform', '').lower()
            content = metadata.get('content', '').strip()

            # Extract optional image path
            image_path_str = metadata.get('image_path', None)
            image_path = None
            if image_path_str:
                image_path = Path(image_path_str)
                if not image_path.exists():
                    logger.error(f"Image file not found: {image_path}")
                    self.log_to_file(f"IMAGE NOT FOUND: {image_path}", "ERROR")
                    update_post_metadata(file_path, {
                        'approval_status': 'error',
                        'error_log': f"Image file not found: {image_path}"
                    })
                    return

            logger.info(f"Platform: {platform}")
            logger.info(f"Content length: {len(content)} characters")
            if image_path:
                logger.info(f"Image: {image_path}")

            # Step 3: Check for duplicates
            content_hash = hash_content(content)
            is_duplicate = check_duplicate(platform, content_hash, self.published_log, window_days=7)

            if is_duplicate:
                logger.warning(f"Duplicate content detected within 7-day window")
                self.log_to_file(f"DUPLICATE: {file_path.name} (hash: {content_hash})", "WARNING")

                # Update status and move to /Done/
                update_post_metadata(file_path, {
                    'approval_status': 'duplicate_skipped',
                    'content_hash': content_hash,
                    'published_at': datetime.now().isoformat()
                })

                done_path = self.done_dir / file_path.name
                file_path.rename(done_path)
                logger.info(f"Moved to /Done/ with duplicate_skipped status")
                return

            # Step 4: Get platform publisher
            try:
                publisher = self.get_publisher(platform)
            except NotImplementedError as e:
                logger.error(str(e))
                self.log_to_file(f"PLATFORM ERROR: {e}", "ERROR")
                return

            # Step 5: Validate content for platform
            is_valid_content, content_error = publisher.validate_content(content, image_path)
            if not is_valid_content:
                logger.error(f"Content validation failed: {content_error}")
                self.log_to_file(f"CONTENT ERROR: {content_error}", "ERROR")

                update_post_metadata(file_path, {
                    'approval_status': 'error',
                    'error_log': content_error
                })
                return

            # Step 6: Publish post
            logger.info(f"Publishing to {platform}...")
            self.log_to_file(f"Publishing to {platform}: {file_path.name}")

            with publisher:
                success, screenshot_path = publisher.publish_post(content, image_path)

            if success:
                # Step 7: Update metadata with success info
                logger.info(f"✅ Publication successful!")
                self.log_to_file(f"SUCCESS: Published {file_path.name} to {platform}")

                # Get relative screenshot path for vault
                screenshot_rel = Path("/Logs/Screenshots") / screenshot_path.name

                update_post_metadata(file_path, {
                    'approval_status': 'published',
                    'published_at': datetime.now().isoformat(),
                    'screenshot_path': str(screenshot_rel),
                    'content_hash': content_hash
                })

                # Step 8: Log publication for deduplication
                log_publication(platform, content_hash, file_path, self.published_log)

                # Step 9: Move to /Done/
                done_path = self.done_dir / file_path.name
                file_path.rename(done_path)
                logger.info(f"Moved to /Done/: {done_path.name}")
                self.log_to_file(f"COMPLETED: {done_path.name}")

            else:
                # Publication failed
                logger.error(f"❌ Publication failed")
                self.log_to_file(f"FAILED: Publication to {platform} failed", "ERROR")

                update_post_metadata(file_path, {
                    'approval_status': 'error',
                    'error_log': 'Publication failed - check social-executor.log for details'
                })

        except SessionExpiredError as e:
            logger.error(f"❌ Session expired: {e}")
            self.log_to_file(f"SESSION EXPIRED: {platform}", "ERROR")

            # Create notification in /Needs_Action/
            notification_path = self.needs_action_dir / f"SESSION_EXPIRED_{platform}.md"
            notification_content = f"""# Session Expired: {platform.title()}

**Date**: {datetime.now().isoformat()}
**Status**: ❌ Authentication required

## Issue

Your {platform.title()} session has expired and the social media executor cannot publish posts.

## Action Required

1. Run the session initialization script:
   ```bash
   cd phase-3-gold/social
   python auth_social.py
   ```

2. Log in to {platform.title()} when prompted

3. Once session is refreshed, the pending post will be automatically retried

## Pending Post

File: `{file_path.name}`

The post remains in `/Approved/` and will be processed once you refresh the session.
"""
            notification_path.write_text(notification_content, encoding='utf-8')
            logger.info(f"Created notification: {notification_path.name}")

        except (DOMSelectorError, PublicationTimeoutError) as e:
            logger.error(f"❌ Platform error: {e}")
            self.log_to_file(f"PLATFORM ERROR: {e}", "ERROR")

            update_post_metadata(file_path, {
                'approval_status': 'error',
                'error_log': str(e)
            })

        except Exception as e:
            logger.error(f"❌ Unexpected error: {e}")
            self.log_to_file(f"ERROR: {e}", "ERROR")

            update_post_metadata(file_path, {
                'approval_status': 'error',
                'error_log': str(e)
            })

    def on_created(self, event: FileCreatedEvent):
        """
        Handle file creation events in /Approved/ directory.

        Args:
            event: FileCreatedEvent from watchdog
        """
        if event.is_directory:
            return

        file_path = Path(event.src_path)

        # Only process SOCIAL_*.md files
        if not file_path.name.startswith("SOCIAL_") or not file_path.suffix == ".md":
            logger.debug(f"Ignoring non-social file: {file_path.name}")
            return

        logger.info(f"Detected new approved post: {file_path.name}")

        # Small delay to ensure file write is complete
        time.sleep(0.5)

        # Handle publication
        self.handle_publication(file_path)


def main():
    """Main entry point for social media executor."""
    parser = argparse.ArgumentParser(
        description="Social Media Executor - Automated post publishing sentinel"
    )
    parser.add_argument(
        '--vault-path',
        type=Path,
        required=True,
        help="Path to AI_Employee_Vault directory"
    )

    args = parser.parse_args()
    vault_dir = args.vault_path

    # Validate vault directory
    if not vault_dir.exists():
        logger.error(f"Vault directory not found: {vault_dir}")
        sys.exit(1)

    approved_dir = vault_dir / "Approved"
    if not approved_dir.exists():
        logger.error(f"Approved directory not found: {approved_dir}")
        sys.exit(1)

    # Start monitoring
    logger.info("="*60)
    logger.info("  Social Media Executor Started")
    logger.info("="*60)
    logger.info(f"Vault: {vault_dir}")
    logger.info(f"Monitoring: {approved_dir}")
    logger.info("Waiting for approved posts...")

    event_handler = SocialMediaEventHandler(vault_dir)
    observer = Observer()
    observer.schedule(event_handler, str(approved_dir), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("\n\nShutting down...")
        observer.stop()

    observer.join()
    logger.info("Social Media Executor stopped")


if __name__ == "__main__":
    main()
