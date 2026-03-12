"""Local skill: execute an approved social media post."""
import logging
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..utils.frontmatter_utils import read_frontmatter, read_body, write_frontmatter
except ImportError:
    from utils.frontmatter_utils import read_frontmatter, read_body, write_frontmatter  # type: ignore[no-redef]

logger = logging.getLogger(__name__)


def execute_social_post(action_file: Path, vault_path: Path) -> None:  # noqa: ARG001
    """Execute an approved social post via MCP social tool.

    NOTE: Full MCP wiring is deferred to Phase 5 (Platinum+).
    This implementation logs the action and marks the file done.

    Args:
        action_file: Path to the claimed ActionFile in In_Progress/.
        vault_path: Unused — kept for consistent skill signature.
    """
    fm = read_frontmatter(action_file)
    body = read_body(action_file)
    platform = fm.get("platform", "unknown")
    source = fm.get("source", action_file.name)

    logger.info(
        "[MCP PLACEHOLDER] Social post execution called — "
        "platform=%s source=%s content_length=%d",
        platform, source, len(body),
    )

    write_frontmatter(action_file, {
        "status": "done",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "mcp_note": "MCP social post tool — implementation deferred to Platinum+",
    })
    logger.info("execute_social_post complete: %s", action_file.name)
