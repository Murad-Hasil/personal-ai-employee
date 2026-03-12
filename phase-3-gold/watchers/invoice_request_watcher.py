"""
Invoice Request Watcher (Phase 3 Gold)

Monitors /Needs_Action for invoice request messages.
Orchestrates: detection → extraction → Odoo draft → approval file → Bank_Transactions.

Author: AI Employee (Phase 3 Gold)
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent

sys.path.insert(0, str(Path(__file__).parent.parent))

from skills.extract_invoice_details import extract_invoice_details, is_invoice_request
from skills.create_draft_invoice import create_draft_invoice
from skills.generate_approval_request import generate_approval_request
from utils.bank_transactions_helper import add_transaction_row
from utils.odoo_error_handler import create_error_notification
from watchers.invoice_watcher_helpers import (
    extract_sender_info,
    write_odoo_offline_notification,
)

logger = logging.getLogger(__name__)


class InvoiceRequestHandler(FileSystemEventHandler):
    """Handle new .md files in /Needs_Action/ for invoice requests."""

    def __init__(self, odoo_client, vault_path: str):
        self.odoo_client = odoo_client
        self.vault_path = vault_path
        super().__init__()

    def on_created(self, event: FileCreatedEvent):
        if event.is_directory:
            return
        file_path = Path(event.src_path)
        if file_path.suffix != '.md':
            return
        if file_path.name.startswith(('REJECT_', 'INVOICE_REQUEST_', 'ODOO_OFFLINE_', 'STARTUP_ERROR_')):
            return
        logger.info(f"New file detected: {file_path.name}")
        try:
            self.process_invoice_request(file_path)
        except Exception as e:
            logger.error(f"Unexpected error processing {file_path.name}: {e}", exc_info=True)

    def process_invoice_request(self, file_path: Path):
        """Full US1 workflow for a single /Needs_Action/ file."""
        content = file_path.read_text(encoding='utf-8')

        if not is_invoice_request(content):
            logger.debug(f"{file_path.name} is not an invoice request — skipping")
            return

        logger.info(f"✓ Invoice request detected: {file_path.name}")
        sender_info = extract_sender_info(content) or {}
        invoice_details = extract_invoice_details(content, sender_info)

        if invoice_details['extraction_confidence'] == 'low':
            logger.warning(f"Low confidence: {invoice_details['needs_review']}")

        # Graceful Odoo degradation (FR-016 / T014)
        try:
            invoice_result = create_draft_invoice(
                self.odoo_client, invoice_details, sender_info
            )
        except Exception as e:
            logger.error(f"Odoo unreachable while processing {file_path.name}: {e}")
            write_odoo_offline_notification(self.vault_path, file_path.name, str(e))
            return  # preserve original file; do not crash

        if not invoice_result.get('success'):
            err = invoice_result.get('error_message', 'Unknown error')
            logger.error(f"Draft creation failed: {err}")
            create_error_notification(
                error_type="INVOICE_CREATION_FAILED",
                error_message=err,
                context={"file": str(file_path)},
                vault_path=self.vault_path,
            )
            return

        odoo_id = invoice_result['odoo_invoice_id']
        logger.info(f"✓ Draft invoice created: ID={odoo_id}")

        # Merge invoice_details into result for approval request (FR-007)
        invoice_result.update({
            'client_name': invoice_details.get('client_name'),
            'amount': invoice_details.get('amount'),
            'currency': invoice_details.get('currency', 'USD'),
            'description': invoice_details.get('description'),
            'due_date': invoice_details.get('due_date'),
            'source_channel': 'needs_action_file',
            'request_date': datetime.utcnow().isoformat() + 'Z',
            'needs_review': invoice_details.get('needs_review', []),
        })

        try:
            approval_file = generate_approval_request(
                invoice_result, content, sender_info, self.vault_path
            )
            logger.info(f"✓ Approval request: {Path(approval_file).name}")
        except Exception as e:
            logger.error(f"Approval file generation failed: {e}")

        # Bank_Transactions.md entry (FR-008 / T012)
        try:
            add_transaction_row(
                transaction_id=f"INV-{odoo_id}",
                date=datetime.utcnow().strftime("%Y-%m-%d"),
                amount=invoice_details.get('amount') or 0.0,
                category='revenue',
                description=invoice_details.get('description', 'Invoice'),
                vault_path=self.vault_path,
            )
            logger.info(f"✓ Bank_Transactions.md entry added: INV-{odoo_id}")
        except Exception as e:
            logger.warning(f"Bank transaction entry failed (non-fatal): {e}")

        # Move to /Done
        done_dir = Path(self.vault_path) / "Done"
        done_dir.mkdir(parents=True, exist_ok=True)
        try:
            file_path.rename(done_dir / file_path.name)
            logger.info(f"✓ Moved {file_path.name} to /Done/")
        except Exception as e:
            logger.warning(f"Could not move file to /Done/: {e}")


def start_invoice_request_watcher(vault_path: Optional[str] = None) -> Observer:
    """
    Start the InvoiceRequestWatcher on /Needs_Action/.

    Returns the Observer so the caller can stop it on shutdown.
    Does NOT block — caller manages the loop.
    """
    if vault_path is None:
        vault_path = os.getenv(
            "VAULT_PATH",
            "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault",
        )

    from orchestrator.odoo_client import OdooClient
    odoo_client = OdooClient(
        url=os.getenv("ODOO_URL"),
        db=os.getenv("ODOO_DB"),
        username=os.getenv("ODOO_USER"),
        password=os.getenv("ODOO_PASSWORD"),
    )

    handler = InvoiceRequestHandler(odoo_client, vault_path)
    observer = Observer()
    needs_action = Path(vault_path) / "Needs_Action"
    needs_action.mkdir(parents=True, exist_ok=True)
    observer.schedule(handler, str(needs_action), recursive=False)
    observer.start()
    logger.info(f"✓ InvoiceRequestWatcher started on {needs_action}")
    return observer
