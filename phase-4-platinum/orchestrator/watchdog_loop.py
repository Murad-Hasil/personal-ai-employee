"""Platinum Watchdog Loop — domain-aware orchestration."""
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from .brain import Brain
from .claim_manager import ClaimManager
from .domain_manager import DomainManager
from .startup_validator import validate_startup
try:
    from ..utils.log_sanitizer import get_sanitizing_filter
    from ..skills.triage_email import triage_email
    from ..skills.draft_social_post import draft_social_post
    from ..skills.finalize_invoice import finalize_invoice
    from ..skills.execute_social_post import execute_social_post
    from ..skills.execute_email_reply import execute_email_reply
except ImportError:
    from utils.log_sanitizer import get_sanitizing_filter  # type: ignore[no-redef]
    from skills.triage_email import triage_email  # type: ignore[no-redef]
    from skills.draft_social_post import draft_social_post  # type: ignore[no-redef]
    from skills.finalize_invoice import finalize_invoice  # type: ignore[no-redef]
    from skills.execute_social_post import execute_social_post  # type: ignore[no-redef]
    from skills.execute_email_reply import execute_email_reply  # type: ignore[no-redef]

load_dotenv()
logger = logging.getLogger(__name__)


def _register_skills(dm: DomainManager, brain: Brain, vault_path: Path) -> None:
    """Register all domain skills with the DomainManager."""
    dm.register("email_triage", lambda f: triage_email(f, brain, vault_path))
    dm.register("social_draft", lambda f: draft_social_post(f, brain, vault_path))
    dm.register("financial_finalization", lambda f: finalize_invoice(f, vault_path))
    dm.register("social_post_execute", lambda f: execute_social_post(f, vault_path))
    dm.register("email_reply_execute", lambda f: execute_email_reply(f, vault_path))


def run_watchdog_loop(vault_path: Path) -> None:
    """Main orchestration loop for Platinum agents.

    Args:
        vault_path: Path to AI_Employee_Vault.
    """
    logging.getLogger().addFilter(get_sanitizing_filter())
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    check_interval = int(os.getenv("WATCHDOG_CHECK_INTERVAL", "60"))
    agent_id = os.getenv("AGENT_ID", "local")
    logger.info("=== Platinum Watchdog Starting (agent=%s, interval=%ds) ===",
                agent_id, check_interval)

    validate_startup(vault_path)

    brain = Brain()
    claim_mgr = ClaimManager(vault_path)
    domain_mgr = DomainManager()
    _register_skills(domain_mgr, brain, vault_path)

    logger.info("All components initialised — entering loop")

    try:
        while True:
            reclaimed = claim_mgr.reclaim_stale(vault_path)
            if reclaimed:
                logger.info("Reclaimed %d stale task(s)", len(reclaimed))

            needs_action = vault_path / "Needs_Action"
            for action_file in sorted(needs_action.glob("*.md")):
                if not domain_mgr.is_mine(action_file):
                    logger.debug("Skipping (domain mismatch): %s", action_file.name)
                    continue
                if not claim_mgr.try_claim(action_file):
                    logger.debug("Skipping (already claimed): %s", action_file.name)
                    continue
                claimed = vault_path / "In_Progress" / agent_id / action_file.name
                try:
                    fm = domain_mgr.get_frontmatter(action_file if action_file.exists() else claimed)
                    task_type = fm.get("task_type", "")
                    skill = domain_mgr.get_skill(task_type)
                    skill(claimed)
                    claim_mgr.release(claimed, "done")
                    logger.info("Completed: %s (%s)", action_file.name, task_type)
                except Exception as exc:
                    logger.error("Task failed [%s]: %s", action_file.name, exc)
                    claim_mgr.release(claimed, "error")

            time.sleep(check_interval)

    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    except Exception as exc:
        logger.critical("Watchdog fatal error: %s", exc, exc_info=True)


if __name__ == "__main__":
    vault_path = Path(os.getenv("VAULT_PATH", "AI_Employee_Vault"))
    run_watchdog_loop(vault_path)
