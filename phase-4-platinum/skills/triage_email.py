"""Cloud skill: triage an incoming email and draft a reply for local approval."""
import logging
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..orchestrator.brain import Brain
    from ..utils.frontmatter_utils import read_frontmatter, read_body, write_frontmatter
except ImportError:
    from orchestrator.brain import Brain  # type: ignore[no-redef]
    from utils.frontmatter_utils import read_frontmatter, read_body, write_frontmatter  # type: ignore[no-redef]

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are an executive assistant. Read the email described below and "
    "produce: (1) a one-sentence triage decision (urgent / routine / ignore), "
    "(2) a professional reply draft of 2-4 sentences. "
    "Format: TRIAGE: <decision>\\nDRAFT:\\n<reply text>"
)


def triage_email(action_file: Path, brain: Brain, vault_path: Path) -> None:
    """Triage an email and write a draft reply to Pending_Approval/.

    Args:
        action_file: Path to the claimed ActionFile in In_Progress/.
        brain: Configured Brain instance.
        vault_path: Path to AI_Employee_Vault.
    """
    fm = read_frontmatter(action_file)
    body = read_body(action_file)
    source = fm.get("source", action_file.name)

    logger.info("Triaging email: %s", action_file.name)

    response = brain.ask(
        prompt=f"Email content:\n\n{body}",
        system=_SYSTEM_PROMPT,
        max_tokens=512,
    )

    out_file = vault_path / "Pending_Approval" / action_file.name
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(
        f"---\ntask_type: email_reply_execute\ndomain: local\n"
        f"status: awaiting_approval\nsource: {source}\n"
        f"created_at: {datetime.now(timezone.utc).isoformat()}\n---\n\n"
        f"# Email Triage Result\n\n**Source**: {source}\n\n"
        f"## Brain Response\n\n{response}\n\n"
        f"---\n*Processed by AI Employee (v0.1) - Verified by Human*\n"
    )
    logger.info("Draft reply written to Pending_Approval/%s", action_file.name)
