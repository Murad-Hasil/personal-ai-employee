#!/usr/bin/env python3
"""
Execute Invoice Confirmation - Action Execution Skill

Confirms Odoo invoices by calling OdooClient.post_invoice() to transition
from Draft → Posted state. Includes health checks and verification.

This skill is invoked after human approval (HITL gate passed).
"""

import logging
from typing import Dict, Any, Optional
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from orchestrator.odoo_client import (
    OdooClient,
    OdooAPIError,
    NotFoundError,
    InvalidStateError,
    ConnectionError as OdooConnectionError
)

logger = logging.getLogger(__name__)


class InvoiceConfirmationError(Exception):
    """Base exception for invoice confirmation failures"""
    pass


class HealthCheckFailed(InvoiceConfirmationError):
    """Raised when pre-confirmation health check fails"""
    pass


def pre_confirmation_health_check(
    odoo_client: OdooClient,
    odoo_invoice_id: int
) -> Dict[str, Any]:
    """
    Verify invoice exists and is in correct state before confirmation.

    T066: Implement pre_confirmation_health_check() - call
          OdooClient.get_invoice_status(odoo_invoice_id)

    T067: Add invoice state validation - verify invoice exists,
          state='draft' (not already posted/cancelled)

    Args:
        odoo_client: Initialized Odoo client instance
        odoo_invoice_id: Odoo invoice ID to check

    Returns:
        Invoice status dictionary

    Raises:
        NotFoundError: If invoice does not exist in Odoo
        InvalidStateError: If invoice not in 'draft' state
        HealthCheckFailed: If health check fails for other reasons
    """
    try:
        # T066: Call OdooClient.get_invoice_status()
        invoice_status = odoo_client.get_invoice_status(odoo_invoice_id)

        logger.info(
            f"Health check for invoice #{odoo_invoice_id}: "
            f"state={invoice_status.get('state')}, "
            f"payment_state={invoice_status.get('payment_state')}"
        )

        # T067: Validate invoice state
        current_state = invoice_status.get('state')

        if current_state != 'draft':
            raise InvalidStateError(
                f"Invoice #{odoo_invoice_id} is in state '{current_state}' "
                f"- can only confirm invoices in 'draft' state"
            )

        logger.info(f"Health check PASSED for invoice #{odoo_invoice_id}")
        return invoice_status

    except NotFoundError:
        logger.error(f"Health check FAILED: Invoice #{odoo_invoice_id} not found in Odoo")
        raise

    except InvalidStateError:
        logger.error(
            f"Health check FAILED: Invoice #{odoo_invoice_id} in invalid state "
            f"(expected 'draft', got '{current_state}')"
        )
        raise

    except Exception as e:
        error_msg = f"Health check FAILED for invoice #{odoo_invoice_id}: {str(e)}"
        logger.error(error_msg)
        raise HealthCheckFailed(error_msg) from e


def confirm_invoice_in_odoo(
    odoo_client: OdooClient,
    odoo_invoice_id: int
) -> Dict[str, Any]:
    """
    Confirm invoice in Odoo (change state from draft to posted).

    T068: Implement confirm_invoice_in_odoo() - call OdooClient.post_invoice(odoo_invoice_id)

    T069: Add post-confirmation verification - re-read invoice state,
          verify state='posted' and capture final invoice number (e.g., INV/2026/0002)

    Args:
        odoo_client: Initialized Odoo client instance
        odoo_invoice_id: Odoo invoice ID to confirm

    Returns:
        Dictionary with confirmation details:
        {
            'invoice_id': int,
            'invoice_number': str,  # e.g., "INV/2026/0002"
            'state': 'posted',
            'amount_total': float,
            'confirmed': True
        }

    Raises:
        OdooAPIError: If confirmation fails
        InvalidStateError: If post-confirmation state is not 'posted'
    """
    try:
        # T068: Call OdooClient.post_invoice()
        logger.info(f"Confirming invoice #{odoo_invoice_id} in Odoo (Draft → Posted)...")
        result = odoo_client.post_invoice(odoo_invoice_id)

        # T069: Post-confirmation verification - re-read invoice state
        logger.debug(f"Verifying post-confirmation state for invoice #{odoo_invoice_id}...")
        verification = odoo_client.get_invoice_status(odoo_invoice_id)

        # Verify state is 'posted'
        if verification.get('state') != 'posted':
            raise InvalidStateError(
                f"Post-confirmation verification failed: expected state='posted', "
                f"got state='{verification.get('state')}'"
            )

        # T069: Capture final invoice number
        invoice_number = verification.get('name', verification.get('number', 'UNKNOWN'))

        confirmation_result = {
            'invoice_id': odoo_invoice_id,
            'invoice_number': invoice_number,
            'state': verification.get('state'),
            'payment_state': verification.get('payment_state'),
            'amount_total': verification.get('amount_total'),
            'confirmed': True
        }

        logger.info(
            f"Invoice confirmation SUCCESS: #{odoo_invoice_id} → {invoice_number} "
            f"(state: {confirmation_result['state']})"
        )

        return confirmation_result

    except InvalidStateError:
        logger.error(f"Post-confirmation verification FAILED for invoice #{odoo_invoice_id}")
        raise

    except Exception as e:
        logger.error(f"Invoice confirmation FAILED for #{odoo_invoice_id}: {str(e)}")
        raise


def capture_invoice_number(confirmation_result: Dict[str, Any]) -> str:
    """
    Extract invoice 'name' field and format confirmation message.

    T070: Implement capture_invoice_number() - extract invoice 'name' field from
          Odoo response, format as "Invoice INV/2026/0002 confirmed"

    Args:
        confirmation_result: Result dictionary from confirm_invoice_in_odoo()

    Returns:
        Formatted confirmation message
    """
    invoice_number = confirmation_result.get('invoice_number', 'UNKNOWN')
    invoice_id = confirmation_result.get('invoice_id')

    # T070: Format confirmation message
    message = f"Invoice {invoice_number} confirmed (ID: #{invoice_id})"

    logger.info(message)
    return message


def execute_full_confirmation_workflow(
    odoo_invoice_id: int,
    odoo_client: Optional[OdooClient] = None
) -> Dict[str, Any]:
    """
    Execute complete invoice confirmation workflow with health checks.

    Workflow:
    1. Pre-confirmation health check (verify exists, state='draft')
    2. Confirm invoice (Draft → Posted)
    3. Post-confirmation verification (verify state='posted', capture invoice number)

    Args:
        odoo_invoice_id: Odoo invoice ID to confirm
        odoo_client: Odoo client instance (optional, will create if not provided)

    Returns:
        Dictionary with workflow results:
        {
            'success': True/False,
            'odoo_invoice_id': int,
            'invoice_number': str,
            'confirmation_message': str,
            'error': str (if success=False)
        }
    """
    try:
        # Initialize Odoo client if not provided
        if odoo_client is None:
            odoo_client = OdooClient()

        # Step 1: Health check
        health_status = pre_confirmation_health_check(odoo_client, odoo_invoice_id)

        # Step 2: Confirm invoice
        confirmation_result = confirm_invoice_in_odoo(odoo_client, odoo_invoice_id)

        # Step 3: Capture invoice number
        confirmation_message = capture_invoice_number(confirmation_result)

        return {
            'success': True,
            'odoo_invoice_id': odoo_invoice_id,
            'invoice_number': confirmation_result['invoice_number'],
            'state': confirmation_result['state'],
            'payment_state': confirmation_result['payment_state'],
            'amount_total': confirmation_result['amount_total'],
            'confirmation_message': confirmation_message,
            'health_check_passed': True,
            'error': None
        }

    except NotFoundError as e:
        return {
            'success': False,
            'odoo_invoice_id': odoo_invoice_id,
            'error': f"Invoice not found: {str(e)}",
            'error_type': 'not_found',
            'health_check_passed': False
        }

    except InvalidStateError as e:
        return {
            'success': False,
            'odoo_invoice_id': odoo_invoice_id,
            'error': f"Invalid state: {str(e)}",
            'error_type': 'invalid_state',
            'health_check_passed': False
        }

    except OdooConnectionError as e:
        return {
            'success': False,
            'odoo_invoice_id': odoo_invoice_id,
            'error': f"Connection failed: {str(e)}",
            'error_type': 'connection_error',
            'health_check_passed': False
        }

    except Exception as e:
        return {
            'success': False,
            'odoo_invoice_id': odoo_invoice_id,
            'error': f"Unexpected error: {str(e)}",
            'error_type': 'unknown',
            'health_check_passed': False
        }


if __name__ == "__main__":
    # Test harness
    import argparse

    parser = argparse.ArgumentParser(description="Confirm Odoo invoice")
    parser.add_argument("invoice_id", type=int, help="Odoo invoice ID to confirm")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    result = execute_full_confirmation_workflow(args.invoice_id)

    print(f"\nConfirmation Result:")
    print(f"  Success: {result['success']}")

    if result['success']:
        print(f"  Invoice Number: {result['invoice_number']}")
        print(f"  Message: {result['confirmation_message']}")
    else:
        print(f"  Error: {result['error']}")
        print(f"  Error Type: {result['error_type']}")
