"""Local skill: execute an approved email reply."""
import logging
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..utils.frontmatter_utils import read_frontmatter, read_body, write_frontmatter
except ImportError:
    from utils.frontmatter_utils import read_frontmatter, read_body, write_frontmatter  # type: ignore[no-redef]

logger = logging.getLogger(__name__)


def execute_email_reply(action_file: Path, vault_path: Path) -> None:  # noqa: ARG001
    """Log and mark an approved email reply as sent.

    Full send integration (Gmail MCP) is deferred to Phase 5.
    """
    fm = read_frontmatter(action_file)
    body = read_body(action_file)
    source = fm.get("source", action_file.name)

    logger.info(
        "[EMAIL REPLY] Executing approved reply — source=%s content_length=%d",
        source, len(body),
    )

    write_frontmatter(action_file, {
        "status": "done",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "execution_note": "Email reply approved and logged — Gmail send deferred to Phase 5",
    })
    logger.info("execute_email_reply complete: %s", action_file.name)
