"""Read and write YAML front-matter in Markdown ActionFiles."""
from pathlib import Path
from typing import Any
import frontmatter


def read_frontmatter(path: Path) -> dict:
    """Parse YAML front-matter from a Markdown file.

    Args:
        path: Path to the Markdown file.

    Returns:
        Dict of front-matter fields; empty dict if none present.
    """
    try:
        post = frontmatter.load(str(path))
        return dict(post.metadata)
    except Exception:
        return {}


def write_frontmatter(path: Path, updates: dict[str, Any]) -> None:
    """Update specific YAML front-matter fields in a Markdown file.

    Existing fields not in `updates` are preserved.
    Body text is preserved unchanged.

    Args:
        path: Path to the Markdown file.
        updates: Key-value pairs to set or overwrite.
    """
    try:
        post = frontmatter.load(str(path))
    except Exception:
        post = frontmatter.Post("")

    for key, value in updates.items():
        post[key] = value

    path.write_text(frontmatter.dumps(post), encoding="utf-8")


def read_body(path: Path) -> str:
    """Return the Markdown body (content after front-matter).

    Args:
        path: Path to the Markdown file.

    Returns:
        Body text string; empty string if unreadable.
    """
    try:
        post = frontmatter.load(str(path))
        return post.content
    except Exception:
        return ""
