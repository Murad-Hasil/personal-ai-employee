"""Cloud skill: draft a social media post for human review."""
import logging
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..orchestrator.brain import Brain
    from ..utils.frontmatter_utils import read_frontmatter, read_body
except ImportError:
    from orchestrator.brain import Brain  # type: ignore[no-redef]
    from utils.frontmatter_utils import read_frontmatter, read_body  # type: ignore[no-redef]

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are a social media strategist. Based on the request below, "
    "write an engaging post (max 280 characters for X/Twitter, ~150 words for LinkedIn). "
    "Include: platform, post text, and 2-3 relevant hashtags. "
    "Format: PLATFORM: <name>\\nPOST:\\n<text>\\nHASHTAGS: <tags>"
)


def draft_social_post(action_file: Path, brain: Brain, vault_path: Path) -> None:
    """Draft a social post and write it to Plans/ for human review.

    Args:
        action_file: Path to the claimed ActionFile in In_Progress/.
        brain: Configured Brain instance.
        vault_path: Path to AI_Employee_Vault.
    """
    fm = read_frontmatter(action_file)
    body = read_body(action_file)
    source = fm.get("source", action_file.name)

    logger.info("Drafting social post: %s", action_file.name)

    response = brain.ask(
        prompt=f"Social post request:\n\n{body}",
        system=_SYSTEM_PROMPT,
        max_tokens=512,
    )

    out_file = vault_path / "Plans" / action_file.name
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(
        f"---\ntask_type: social_post_execute\ndomain: local\n"
        f"status: draft\nrequires_approval: true\nsource: {source}\n"
        f"created_at: {datetime.now(timezone.utc).isoformat()}\n---\n\n"
        f"# Social Post Draft\n\n**Source**: {source}\n\n"
        f"## Draft\n\n{response}\n"
    )
    logger.info("Social post draft written to Plans/%s", action_file.name)
