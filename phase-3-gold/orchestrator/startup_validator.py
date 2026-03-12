"""
Startup Validator

Validates all prerequisites before the watchdog loop begins.
Writes human-readable STARTUP_ERROR_*.md on any failure and exits.

Author: AI Employee (Phase 3 Gold)
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_ENV_VARS = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD", "VAULT_PATH"]


def _write_startup_error(vault_path: Path, error_type: str, description: str, steps: list[str]) -> None:
    """Write STARTUP_ERROR_*.md to /Needs_Action/ with remediation steps."""
    needs_action = vault_path / "Needs_Action"
    needs_action.mkdir(parents=True, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filepath = needs_action / f"STARTUP_ERROR_{ts}.md"
    numbered = "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps))
    content = f"""---
type: startup_error
error_type: {error_type}
timestamp: {datetime.utcnow().isoformat()}Z
---

# AI Employee Startup Error

**Error**: {description}

## Remediation Steps

{numbered}
"""
    filepath.write_text(content, encoding='utf-8')
    logger.critical(f"[STARTUP ERROR] {description} — see {filepath.name}")


def validate_env_vars(vault_path: Path) -> None:
    """Check all required env vars are set. Exit(1) on failure."""
    missing = [v for v in REQUIRED_ENV_VARS if not os.environ.get(v)]
    if missing:
        _write_startup_error(
            vault_path,
            error_type="missing_env",
            description=f"Missing required environment variables: {', '.join(missing)}",
            steps=[
                f"Open `.env` and add: {', '.join(missing)}",
                "See `.env.example` for the full list of required variables.",
                "Restart the orchestrator after updating `.env`.",
            ],
        )
        sys.exit(1)
    logger.info(f"✓ All required env vars present: {REQUIRED_ENV_VARS}")


def validate_vault_directories(vault_path: Path) -> None:
    """Ensure required vault directories exist. Exit(1) on failure."""
    required = [
        vault_path / "Approved",
        vault_path / "Done",
        vault_path / "Needs_Action",
        vault_path / "Pending_Approval",
        vault_path / "Logs",
    ]
    for d in required:
        try:
            d.mkdir(parents=True, exist_ok=True)
            logger.info(f"✓ Vault dir verified: {d.name}/")
        except Exception as e:
            _write_startup_error(
                vault_path,
                error_type="vault_missing",
                description=f"Cannot create vault directory {d}: {e}",
                steps=[
                    f"Manually create {d} or check filesystem permissions.",
                    "Verify VAULT_PATH in .env points to an accessible directory.",
                ],
            )
            sys.exit(1)


def validate_odoo_connection(vault_path: Path) -> None:
    """Test Odoo auth. Exit(1) on failure."""
    from orchestrator.odoo_client import OdooClient
    try:
        client = OdooClient()
        client.authenticate()
        logger.info("✓ Odoo authentication verified")
    except Exception as e:
        _write_startup_error(
            vault_path,
            error_type="odoo_auth_failed",
            description=f"Odoo authentication failed: {e}",
            steps=[
                "Verify ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD in .env.",
                "Confirm Odoo is running and reachable from this machine.",
                "Test manually: curl $ODOO_URL/web/database/list",
            ],
        )
        sys.exit(1)


def validate_startup(vault_path: Path) -> None:
    """Run all startup checks in sequence. Any failure writes error file and exits."""
    logger.info("[STARTUP] Validating environment...")
    validate_env_vars(vault_path)
    validate_vault_directories(vault_path)
    validate_odoo_connection(vault_path)
    logger.info("[STARTUP] All checks passed — system ready")
