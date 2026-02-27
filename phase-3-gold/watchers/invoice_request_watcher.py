"""
Invoice Request Watcher (Phase 3 Gold)

Monitors /Needs_Action folder for invoice request messages.
Orchestrates the full workflow: detection → extraction → draft creation → approval generation.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import os
import sys
import logging
import time
from pathlib import Path
from typing import Dict, Any, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from phase_3_gold.orchestrator.odoo_client import OdooClient
from phase_3_gold.skills.extract_invoice_details import extract_invoice_details, is_invoice_request
from phase_3_gold.skills.create_draft_invoice import create_draft_invoice
from phase_3_gold.skills.generate_approval_request import generate_approval_request
from phase_3_gold.utils.odoo_error_handler import create_error_notification

logger = logging.getLogger(__name__)


class InvoiceRequestHandler(FileSystemEventHandler):
    """
    Handle new files in /Needs_Action for invoice requests.
    """

    def __init__(self, odoo_client: OdooClient, vault_path: str):
        """
        Initialize handler with Odoo client.

        Args:
            odoo_client: Initialized OdooClient instance
            vault_path: Path to AI_Employee_Vault
        """
        self.odoo_client = odoo_client
        self.vault_path = vault_path
        self.needs_action_dir = Path(vault_path) / "Needs_Action"
        super().__init__()

    def on_created(self, event: FileCreatedEvent):
        """
        Handle new file creation in /Needs_Action.

        Args:
            event: FileCreatedEvent from watchdog
        """
        if event.is_directory:
            return

        file_path = Path(event.src_path)

        # Only process markdown files
        if file_path.suffix != '.md':
            return

        # Skip files that start with REJECT_ or INVOICE_REQUEST_ (already processed)
        if file_path.name.startswith('REJECT_') or file_path.name.startswith('INVOICE_REQUEST_'):
            return

        logger.info(f"New file detected: {file_path}")

        # Process file
        try:
            self.process_invoice_request(file_path)
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}", exc_info=True)
            # Create error notification
            create_error_notification(
                error_type="INVOICE_PROCESSING_ERROR",
                error_message=f"Failed to process invoice request from {file_path.name}: {e}",
                context={
                    "file_path": str(file_path),
                    "error": str(e)
                },
                vault_path=self.vault_path
            )

    def process_invoice_request(self, file_path: Path):
        """
        Process a single file for invoice request.

        Workflow:
        1. Read file content
        2. Check if it contains invoice keywords
        3. Extract sender info from YAML frontmatter (if present)
        4. Extract invoice details using regex
        5. Create draft invoice in Odoo
        6. Generate approval request file in /Pending_Approval
        7. Move original file to /Done

        Args:
            file_path: Path to the file to process
        """
        logger.info(f"Processing invoice request: {file_path}")

        # Read file content
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check if message is an invoice request
        if not is_invoice_request(content):
            logger.debug(f"File {file_path.name} is not an invoice request, skipping")
            return

        logger.info(f"✓ Detected invoice request in {file_path.name}")

        # Extract sender info from YAML frontmatter (if present)
        sender_info = self.extract_sender_info(content)

        # Extract invoice details
        invoice_details = extract_invoice_details(content, sender_info)
        logger.info(f"Extracted invoice details: {invoice_details}")

        # Check extraction confidence
        if invoice_details['extraction_confidence'] == 'low':
            logger.warning(f"Low extraction confidence: {invoice_details['needs_review']}")

        # Create draft invoice in Odoo
        invoice_result = create_draft_invoice(
            self.odoo_client,
            invoice_details,
            sender_info
        )

        # Check if draft creation succeeded
        if not invoice_result.get('success'):
            error_msg = invoice_result.get('error_message', 'Unknown error')
            logger.error(f"Failed to create draft invoice: {error_msg}")
            # Create error notification
            create_error_notification(
                error_type="INVOICE_CREATION_FAILED",
                error_message=f"Failed to create draft invoice: {error_msg}",
                context={
                    "file_path": str(file_path),
                    "invoice_details": invoice_details,
                    "sender_info": sender_info,
                    "error": error_msg
                },
                vault_path=self.vault_path
            )
            return

        logger.info(
            f"✓ Created draft invoice: {invoice_result['invoice_number']} "
            f"(ID: {invoice_result['odoo_invoice_id']})"
        )

        # Generate approval request file
        try:
            approval_file = generate_approval_request(
                invoice_result,
                content,
                sender_info,
                self.vault_path
            )
            logger.info(f"✓ Generated approval request: {approval_file}")
        except Exception as e:
            logger.error(f"Failed to generate approval request: {e}", exc_info=True)
            # Create error notification but don't fail the whole workflow
            create_error_notification(
                error_type="APPROVAL_FILE_GENERATION_FAILED",
                error_message=f"Draft invoice created but approval file generation failed: {e}",
                context={
                    "invoice_result": invoice_result,
                    "error": str(e)
                },
                vault_path=self.vault_path
            )

        # Move original file to /Done
        try:
            done_dir = Path(self.vault_path) / "Done"
            done_dir.mkdir(parents=True, exist_ok=True)
            done_path = done_dir / file_path.name
            file_path.rename(done_path)
            logger.info(f"✓ Moved {file_path.name} to /Done")
        except Exception as e:
            logger.warning(f"Failed to move file to /Done: {e}")

    def extract_sender_info(self, content: str) -> Optional[Dict[str, str]]:
        """
        Extract sender info from YAML frontmatter.

        Looks for:
        - sender_email
        - sender_phone
        - sender_name
        - from (fallback for name)

        Args:
            content: File content

        Returns:
            dict: {email, phone, name} or None if no frontmatter
        """
        import re

        # Check for YAML frontmatter
        frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not frontmatter_match:
            return None

        frontmatter_text = frontmatter_match.group(1)
        sender_info = {}

        # Extract email
        email_match = re.search(r'sender_email:\s*(.+)', frontmatter_text)
        if email_match:
            sender_info['email'] = email_match.group(1).strip().strip('"')

        # Extract phone
        phone_match = re.search(r'sender_phone:\s*(.+)', frontmatter_text)
        if phone_match:
            sender_info['phone'] = phone_match.group(1).strip().strip('"')

        # Extract name
        name_match = re.search(r'sender_name:\s*(.+)', frontmatter_text)
        if not name_match:
            name_match = re.search(r'from:\s*(.+)', frontmatter_text)
        if name_match:
            sender_info['name'] = name_match.group(1).strip().strip('"')

        return sender_info if sender_info else None


def start_invoice_request_watcher(vault_path: Optional[str] = None):
    """
    Start the invoice request watcher daemon.

    Args:
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)
    """
    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault")

    logger.info(f"Starting invoice request watcher for {vault_path}/Needs_Action")

    # Initialize Odoo client
    try:
        odoo_client = OdooClient(
            url=os.getenv("ODOO_URL"),
            db=os.getenv("ODOO_DB"),
            username=os.getenv("ODOO_USER"),
            password=os.getenv("ODOO_PASSWORD")
        )
        logger.info("✓ Connected to Odoo")
    except Exception as e:
        logger.error(f"Failed to initialize Odoo client: {e}", exc_info=True)
        create_error_notification(
            error_type="ODOO_CONNECTION_FAILED",
            error_message=f"Failed to connect to Odoo: {e}",
            context={"error": str(e)},
            vault_path=vault_path
        )
        raise

    # Create event handler
    event_handler = InvoiceRequestHandler(odoo_client, vault_path)

    # Create observer
    observer = Observer()
    needs_action_dir = Path(vault_path) / "Needs_Action"
    needs_action_dir.mkdir(parents=True, exist_ok=True)

    observer.schedule(event_handler, str(needs_action_dir), recursive=False)
    observer.start()

    logger.info(f"✓ Watching {needs_action_dir} for invoice requests")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping invoice request watcher...")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Load environment variables
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent.parent / "phase-1-bronze" / ".env"
    load_dotenv(env_path)

    # Start watcher
    start_invoice_request_watcher()
