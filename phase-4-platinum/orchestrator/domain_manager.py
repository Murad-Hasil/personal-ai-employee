"""Domain Manager — routes ActionFiles to the correct agent and skill."""
import logging
import os
from pathlib import Path
from typing import Callable

try:
    from ..utils.frontmatter_utils import read_frontmatter
except ImportError:
    from utils.frontmatter_utils import read_frontmatter  # type: ignore[no-redef]

logger = logging.getLogger(__name__)

_CLOUD_TASKS = {"email_triage", "social_draft", "health_check"}
_LOCAL_TASKS = {"financial_finalization", "whatsapp_dispatch", "social_post_execute",
                "email_reply_execute"}


class UnknownTaskTypeError(Exception):
    """Raised when task_type has no registered skill."""


class DomainManager:
    """Determines if an ActionFile belongs to this agent and dispatches skills.

    Reads AGENT_DOMAIN from env to identify this agent's domain.
    """

    def __init__(self) -> None:
        self._domain = os.getenv("AGENT_DOMAIN", "local").lower()
        self._skills: dict[str, Callable] = {}
        logger.info("DomainManager initialised for domain: %s", self._domain)

    def is_mine(self, action_file: Path) -> bool:
        """Return True if this agent should process the file.

        Reads `domain` field from YAML front-matter.
        Files with missing domain field default to 'local' (safer agent).
        """
        fm = read_frontmatter(action_file)
        file_domain = fm.get("domain", "local").lower()
        return file_domain == self._domain

    def get_frontmatter(self, action_file: Path) -> dict:
        """Return front-matter dict for the given file."""
        return read_frontmatter(action_file)

    def register(self, task_type: str, skill_fn: Callable) -> None:
        """Register a skill function for a task_type."""
        self._skills[task_type] = skill_fn
        logger.debug("Registered skill for task_type: %s", task_type)

    def get_skill(self, task_type: str) -> Callable:
        """Return the skill callable for task_type.

        Raises:
            UnknownTaskTypeError: If no skill is registered.
        """
        if task_type not in self._skills:
            raise UnknownTaskTypeError(
                f"No skill registered for task_type '{task_type}'. "
                f"Registered: {sorted(self._skills)}"
            )
        return self._skills[task_type]
