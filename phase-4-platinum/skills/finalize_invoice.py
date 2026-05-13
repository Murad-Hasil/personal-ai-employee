"""Local skill: confirm an Odoo draft invoice."""
import logging
import os
import xmlrpc.client
from datetime import datetime, timezone
from pathlib import Path

try:
    from ..utils.frontmatter_utils import read_frontmatter, write_frontmatter
except ImportError:
    from utils.frontmatter_utils import read_frontmatter, write_frontmatter  # type: ignore[no-redef]

logger = logging.getLogger(__name__)


def _get_odoo_connection() -> tuple:
    """Return (models_proxy, uid, db, password) for Odoo XML-RPC."""
    url = os.getenv("ODOO_URL", "")
    db = os.getenv("ODOO_DB", "")
    username = os.getenv("ODOO_USERNAME", "")
    password = os.getenv("ODOO_PASSWORD", "")
    if not all([url, db, username, password]):
        raise EnvironmentError(
            "Odoo credentials incomplete. Required: ODOO_URL, ODOO_DB, "
            "ODOO_USERNAME, ODOO_PASSWORD"
        )
    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(db, username, password, {})
    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    return models, uid, db, password


def finalize_invoice(action_file: Path, vault_path: Path) -> None:  # noqa: ARG001
    """Confirm an Odoo draft invoice.

    Reads `odoo_invoice_id` from YAML front-matter and calls action_post().

    Args:
        action_file: Path to the claimed ActionFile in In_Progress/.
        vault_path: Unused — kept for consistent skill signature.
    """
    fm = read_frontmatter(action_file)
    invoice_id = fm.get("odoo_invoice_id")
    if not invoice_id:
        raise ValueError(f"odoo_invoice_id missing in {action_file.name}")

    logger.info("Finalising Odoo invoice #%s", invoice_id)
    models, uid, db, password = _get_odoo_connection()
    models.execute_kw(
        db, uid, password,
        "account.move", "action_post",
        [[int(invoice_id)]],
    )
    write_frontmatter(action_file, {
        "status": "done",
        "completed_at": datetime.now(timezone.utc).isoformat(),
    })
    logger.info("Invoice #%s confirmed", invoice_id)
