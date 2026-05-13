"""
Deduplicator Utility - Prevent duplicate post publishing

This module provides SHA256-based content hashing and 7-day window duplicate detection
to prevent accidental re-posting of identical content.
"""

import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional


def hash_content(post_text: str) -> str:
    """
    Generate SHA256 hash of post content for deduplication.

    Args:
        post_text: The post content text (excluding metadata)

    Returns:
        Hexadecimal SHA256 hash string
    """
    # Normalize content: strip whitespace, lowercase for consistent hashing
    normalized_content = post_text.strip()

    # Generate SHA256 hash
    hash_object = hashlib.sha256(normalized_content.encode('utf-8'))
    return hash_object.hexdigest()


def check_duplicate(
    platform: str,
    content_hash: str,
    log_path: Path,
    window_days: int = 7
) -> bool:
    """
    Check if content hash exists in publication log within time window.

    Args:
        platform: Social media platform name (e.g., 'linkedin', 'x')
        content_hash: SHA256 hash of post content
        log_path: Path to social-published.log file
        window_days: Number of days to check for duplicates (default: 7)

    Returns:
        True if duplicate found within window, False otherwise
    """
    if not log_path.exists():
        # No log file means no publications yet, so no duplicates
        return False

    # Calculate cutoff date
    cutoff_date = datetime.now() - timedelta(days=window_days)

    # Read log file and check for duplicates
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()

                # Skip empty lines and comments
                if not line or line.startswith('#'):
                    continue

                # Parse pipe-delimited format: timestamp|platform|hash|file_path
                parts = line.split('|')
                if len(parts) < 3:
                    continue  # Malformed line, skip

                timestamp_str, log_platform, log_hash = parts[0], parts[1], parts[2]

                # Check if platform matches
                if log_platform != platform:
                    continue

                # Parse timestamp
                try:
                    log_timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    continue  # Invalid timestamp, skip

                # Check if within time window
                if log_timestamp < cutoff_date:
                    continue  # Too old, skip

                # Check if hash matches
                if log_hash == content_hash:
                    return True  # Duplicate found!

    except IOError as e:
        # If we can't read the log, assume no duplicates (fail open)
        print(f"Warning: Could not read publication log: {e}")
        return False

    return False  # No duplicate found


def log_publication(
    platform: str,
    content_hash: str,
    file_path: Path,
    log_path: Path
) -> None:
    """
    Append publication record to deduplication log.

    Args:
        platform: Social media platform name
        content_hash: SHA256 hash of post content
        file_path: Path to the published post file
        log_path: Path to social-published.log file
    """
    timestamp = datetime.now().isoformat()

    # Format: timestamp|platform|hash|file_path
    log_entry = f"{timestamp}|{platform}|{content_hash}|{file_path}\n"

    # Ensure log directory exists
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Append to log (create if doesn't exist)
    try:
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(log_entry)
    except IOError as e:
        print(f"Error: Could not write to publication log: {e}")
        # Don't raise - publication already succeeded, log failure is non-critical
