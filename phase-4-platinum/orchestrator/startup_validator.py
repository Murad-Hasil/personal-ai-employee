"""Startup validation for Phase 4 Platinum agents."""
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

_REQUIRED_ENV = ["AGENT_ID", "AGENT_DOMAIN", "VAULT_PATH"]
_VALID_PROVIDERS = {"anthropic", "groq", "openrouter"}


def _write_error(vault_path: Path, message: str) -> None:
    """Write a STARTUP_ERROR.md to the vault Logs folder."""
    try:
        logs_dir = vault_path / "Logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        error_file = logs_dir / "STARTUP_ERROR.md"
        timestamp = datetime.utcnow().isoformat() + "Z"
        error_file.write_text(
            f"---\nstatus: startup_error\ntimestamp: {timestamp}\n---\n\n"
            f"# Startup Error\n\n{message}\n"
        )
    except Exception as exc:
        logger.error("Could not write STARTUP_ERROR.md: %s", exc)


def validate_startup(vault_path: Path) -> None:
    """Run 3-stage startup validation.

    Stage 1: Required env vars present.
    Stage 2: LLM_PROVIDER is valid.
    Stage 3: vault_path exists and In_Progress/<AGENT_ID>/ folder exists.

    Args:
        vault_path: Path to AI_Employee_Vault.

    Exits with code 1 on any failure after writing STARTUP_ERROR.md.
    """
    errors: list[str] = []

    # Stage 1: Required env vars
    for key in _REQUIRED_ENV:
        if not os.getenv(key):
            errors.append(f"Missing required env var: {key}")

    # Stage 2: LLM_PROVIDER value
    provider = os.getenv("LLM_PROVIDER", "anthropic")
    if provider.lower() not in _VALID_PROVIDERS:
        errors.append(
            f"Invalid LLM_PROVIDER '{provider}'. Valid: {sorted(_VALID_PROVIDERS)}"
        )

    # Stage 3: Vault and In_Progress folder
    if not vault_path.exists():
        errors.append(f"VAULT_PATH does not exist: {vault_path}")
    else:
        agent_id = os.getenv("AGENT_ID", "local")
        in_progress = vault_path / "In_Progress" / agent_id
        in_progress.mkdir(parents=True, exist_ok=True)
        logger.info("Created In_Progress/%s folder", agent_id)

    if errors:
        msg = "\n".join(f"- {e}" for e in errors)
        logger.critical("Startup validation failed:\n%s", msg)
        _write_error(vault_path, msg)
        sys.exit(1)

    logger.info("Startup validation passed (3/3 stages OK)")
