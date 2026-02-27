"""
Post Parser Utility - Parse and validate social media post files

This module provides functions to parse YAML front-matter from Markdown files
and validate post file structure and content.
"""

import yaml
import re
from pathlib import Path
from typing import Dict, Any, Tuple


def parse_yaml_frontmatter(file_path: Path) -> Dict[str, Any]:
    """
    Parse YAML front-matter from a Markdown file.

    Args:
        file_path: Path to the Markdown file with YAML front-matter

    Returns:
        Dictionary containing parsed YAML metadata

    Raises:
        ValueError: If front-matter is missing or invalid
        FileNotFoundError: If file does not exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Post file not found: {file_path}")

    content = file_path.read_text(encoding='utf-8')

    # Match YAML front-matter between --- delimiters
    frontmatter_match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)

    if not frontmatter_match:
        raise ValueError(f"No YAML front-matter found in {file_path}")

    yaml_content = frontmatter_match.group(1)

    try:
        metadata = yaml.safe_load(yaml_content)
        if not isinstance(metadata, dict):
            raise ValueError("Front-matter must be a YAML dictionary")
        return metadata
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML front-matter in {file_path}: {e}")


def validate_post_file(file_path: Path) -> Tuple[bool, str]:
    """
    Validate post file structure and required fields.

    Args:
        file_path: Path to the post file

    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if validation passes, False otherwise
        - error_message: Empty string if valid, otherwise describes validation failure
    """
    try:
        metadata = parse_yaml_frontmatter(file_path)
    except (FileNotFoundError, ValueError) as e:
        return False, str(e)

    # Required fields
    required_fields = ['platform', 'content', 'draft_date', 'approval_status']
    missing_fields = [field for field in required_fields if field not in metadata]

    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}"

    # Validate platform
    valid_platforms = ['linkedin', 'x', 'facebook', 'instagram']
    platform = metadata.get('platform', '').lower()

    # Handle multi-platform (e.g., "linkedin+x")
    if '+' in platform:
        platforms = platform.split('+')
        invalid = [p for p in platforms if p not in valid_platforms]
        if invalid:
            return False, f"Invalid platforms: {', '.join(invalid)}"
    elif platform not in valid_platforms:
        return False, f"Invalid platform: {platform}. Must be one of: {', '.join(valid_platforms)}"

    # Validate content is not empty
    content = metadata.get('content', '').strip()
    if not content:
        return False, "Content field cannot be empty"

    # Validate approval_status
    valid_statuses = ['pending', 'approved', 'published', 'rejected', 'duplicate_skipped', 'error']
    approval_status = metadata.get('approval_status')
    if approval_status not in valid_statuses:
        return False, f"Invalid approval_status: {approval_status}. Must be one of: {', '.join(valid_statuses)}"

    return True, ""


def get_post_content(file_path: Path) -> str:
    """
    Extract post content from YAML front-matter.

    Args:
        file_path: Path to the post file

    Returns:
        Post content string

    Raises:
        ValueError: If content field is missing
    """
    metadata = parse_yaml_frontmatter(file_path)
    content = metadata.get('content')

    if content is None:
        raise ValueError(f"No 'content' field in {file_path}")

    return content.strip()


def update_post_metadata(file_path: Path, updates: Dict[str, Any]) -> None:
    """
    Update specific fields in YAML front-matter while preserving file structure.

    Args:
        file_path: Path to the post file
        updates: Dictionary of fields to update
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Post file not found: {file_path}")

    content = file_path.read_text(encoding='utf-8')

    # Extract front-matter and body
    frontmatter_match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', content, re.DOTALL)

    if not frontmatter_match:
        raise ValueError(f"No YAML front-matter found in {file_path}")

    yaml_content = frontmatter_match.group(1)
    body_content = frontmatter_match.group(2)

    # Parse, update, and re-serialize YAML
    metadata = yaml.safe_load(yaml_content)
    metadata.update(updates)

    # Write updated file
    updated_yaml = yaml.dump(metadata, default_flow_style=False, allow_unicode=True, sort_keys=False)
    updated_content = f"---\n{updated_yaml}---\n{body_content}"

    file_path.write_text(updated_content, encoding='utf-8')
