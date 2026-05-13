"""
Invoice Workflow Orchestrator

Coordinates the end-to-end invoice workflow:
1. Detection and extraction
2. Draft creation
3. Approval generation
4. Error handling and notifications

Provides a unified interface for invoice processing.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import logging
import os
from typing import Dict, Any, Optional
from pathlib import Path

from phase_3_gold.orchestrator.odoo_client import OdooClient
from phase_3_gold.skills.extract_invoice_details import extract_invoice_details, is_invoice_request
from phase_3_gold.skills.create_draft_invoice import create_draft_invoice
from phase_3_gold.skills.generate_approval_request import generate_approval_request
from phase_3_gold.utils.odoo_error_handler import create_error_notification, log_audit_entry

logger = logging.getLogger(__name__)


class InvoiceWorkflow:
    """
    Orchestrates invoice processing workflow from detection to approval.
    """

    def __init__(self, odoo_client: OdooClient, vault_path: Optional[str] = None):
        """
        Initialize workflow orchestrator.

        Args:
            odoo_client: Initialized OdooClient instance
            vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)
        """
        self.odoo_client = odoo_client
        self.vault_path = vault_path or os.getenv(
            "VAULT_PATH",
            "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault"
        )

    def process_message(
        self,
        message_content: str,
        sender_info: Optional[Dict[str, str]] = None,
        source_file: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a message for invoice request.

        This is the main entry point for the invoice workflow.

        Args:
            message_content: Message text
            sender_info: Optional dict with email/phone/name
            source_file: Optional path to source file (for tracking)

        Returns:
            dict: {
                'success': bool,
                'invoice_created': bool,
                'approval_file_created': bool,
                'invoice_result': dict | None,
                'approval_file_path': str | None,
                'error_message': str | None,
                'needs_review': list[str]
            }
        """
        logger.info("Processing message for invoice request")

        result = {
            'success': False,
            'invoice_created': False,
            'approval_file_created': False,
            'invoice_result': None,
            'approval_file_path': None,
            'error_message': None,
            'needs_review': []
        }

        try:
            # Step 1: Detect invoice request
            if not is_invoice_request(message_content):
                logger.info("Message is not an invoice request")
                result['error_message'] = "Not an invoice request"
                return result

            logger.info("✓ Detected invoice request")

            # Step 2: Extract invoice details
            invoice_details = extract_invoice_details(message_content, sender_info)
            logger.info(f"Extracted details: confidence={invoice_details['extraction_confidence']}")

            # Track what needs review
            result['needs_review'] = invoice_details['needs_review']

            # Step 3: Create draft invoice
            invoice_result = create_draft_invoice(
                self.odoo_client,
                invoice_details,
                sender_info
            )

            if not invoice_result.get('success'):
                error_msg = invoice_result.get('error_message', 'Unknown error')
                logger.error(f"Failed to create draft invoice: {error_msg}")
                result['error_message'] = error_msg

                # Create error notification
                create_error_notification(
                    error_type="INVOICE_CREATION_FAILED",
                    error_message=f"Failed to create draft invoice: {error_msg}",
                    context={
                        "source_file": source_file,
                        "invoice_details": invoice_details,
                        "sender_info": sender_info,
                        "error": error_msg
                    },
                    vault_path=self.vault_path
                )
                return result

            logger.info(
                f"✓ Created draft invoice: {invoice_result['invoice_number']} "
                f"(ID: {invoice_result['odoo_invoice_id']})"
            )
            result['invoice_created'] = True
            result['invoice_result'] = invoice_result

            # Step 4: Generate approval request
            try:
                approval_file = generate_approval_request(
                    invoice_result,
                    message_content,
                    sender_info,
                    self.vault_path
                )
                logger.info(f"✓ Generated approval request: {approval_file}")
                result['approval_file_created'] = True
                result['approval_file_path'] = approval_file
            except Exception as e:
                logger.error(f"Failed to generate approval request: {e}", exc_info=True)
                result['error_message'] = f"Draft created but approval generation failed: {e}"

                # Create error notification
                create_error_notification(
                    error_type="APPROVAL_FILE_GENERATION_FAILED",
                    error_message=f"Draft invoice created but approval file generation failed: {e}",
                    context={
                        "invoice_result": invoice_result,
                        "error": str(e)
                    },
                    vault_path=self.vault_path
                )
                # Don't fail the whole workflow since draft was created
                result['success'] = True
                return result

            # Step 5: Success!
            result['success'] = True
            logger.info("✓ Invoice workflow completed successfully")
            return result

        except Exception as e:
            logger.error(f"Invoice workflow failed: {e}", exc_info=True)
            result['error_message'] = str(e)

            # Create error notification
            create_error_notification(
                error_type="INVOICE_WORKFLOW_ERROR",
                error_message=f"Invoice workflow error: {e}",
                context={
                    "source_file": source_file,
                    "sender_info": sender_info,
                    "error": str(e)
                },
                vault_path=self.vault_path
            )
            return result

    def get_workflow_stats(self) -> Dict[str, Any]:
        """
        Get workflow statistics from audit log.

        Returns:
            dict: {
                'total_invoices_created': int,
                'total_successful': int,
                'total_failed': int,
                'success_rate': float
            }
        """
        log_file = Path(self.vault_path) / "Logs" / "odoo-integration.log"

        if not log_file.exists():
            return {
                'total_invoices_created': 0,
                'total_successful': 0,
                'total_failed': 0,
                'success_rate': 0.0
            }

        try:
            import json

            total_invoices = 0
            successful = 0
            failed = 0

            with open(log_file, 'r') as f:
                for line in f:
                    if not line.strip() or line.startswith('#'):
                        continue
                    try:
                        entry = json.loads(line)
                        if entry.get('operation') == 'create_invoice':
                            total_invoices += 1
                            if entry.get('success'):
                                successful += 1
                            else:
                                failed += 1
                    except json.JSONDecodeError:
                        continue

            success_rate = (successful / total_invoices * 100) if total_invoices > 0 else 0.0

            return {
                'total_invoices_created': total_invoices,
                'total_successful': successful,
                'total_failed': failed,
                'success_rate': success_rate
            }

        except Exception as e:
            logger.error(f"Failed to get workflow stats: {e}", exc_info=True)
            return {
                'total_invoices_created': 0,
                'total_successful': 0,
                'total_failed': 0,
                'success_rate': 0.0
            }


def create_invoice_from_message(
    message_content: str,
    sender_info: Optional[Dict[str, str]] = None,
    odoo_url: Optional[str] = None,
    odoo_db: Optional[str] = None,
    odoo_user: Optional[str] = None,
    odoo_password: Optional[str] = None,
    vault_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Convenience function to create invoice from message (creates OdooClient internally).

    Args:
        message_content: Message text containing invoice request
        sender_info: Optional dict with email/phone/name
        odoo_url: Odoo URL (default: from env ODOO_URL)
        odoo_db: Odoo database (default: from env ODOO_DB)
        odoo_user: Odoo user (default: from env ODOO_USER)
        odoo_password: Odoo password (default: from env ODOO_PASSWORD)
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)

    Returns:
        dict: Workflow result (see InvoiceWorkflow.process_message)

    Raises:
        Exception: If Odoo connection fails
    """
    # Initialize Odoo client
    odoo_client = OdooClient(
        url=odoo_url,
        db=odoo_db,
        username=odoo_user,
        password=odoo_password
    )

    # Create workflow
    workflow = InvoiceWorkflow(odoo_client, vault_path)

    # Process message
    return workflow.process_message(message_content, sender_info)
