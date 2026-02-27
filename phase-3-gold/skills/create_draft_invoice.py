"""
Create Draft Invoice Skill

Uses OdooClient to create draft invoices with partner matching.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import logging
import sys
from typing import Dict, Any, Optional
from datetime import datetime, date, timedelta
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from phase_3_gold.orchestrator.odoo_client import OdooClient, ValidationError, NotFoundError
from phase_3_gold.utils import partner_matcher
from phase_3_gold.utils.odoo_error_handler import log_audit_entry
import time

logger = logging.getLogger(__name__)


def create_draft_invoice(
    odoo_client: OdooClient,
    invoice_details: Dict[str, Any],
    sender_info: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Create draft invoice in Odoo with partner matching.

    Args:
        odoo_client: Initialized OdooClient instance
        invoice_details: Dict from extract_invoice_details()
        sender_info: Optional dict with sender's email/phone/name

    Returns:
        dict: {
            'odoo_invoice_id': int,
            'odoo_invoice_url': str,
            'invoice_number': str,
            'amount_total': float,
            'state': 'draft',
            'partner_id': int,
            'partner_name': str,
            'success': bool,
            'error_message': str | None
        }
    """
    start_time = time.time()
    logger.info("Creating draft invoice in Odoo")

    try:
        # Step 1: Find or create partner
        partner_id, partner_name = find_or_create_partner(
            odoo_client,
            invoice_details.get('client_name'),
            sender_info
        )

        if not partner_id:
            error_msg = "Could not find or create partner"
            logger.error(error_msg)
            return {
                'success': False,
                'error_message': error_msg,
                'partner_id': None,
                'partner_name': None
            }

        logger.info(f"Using partner: {partner_name} (ID: {partner_id})")

        # Step 2: Prepare invoice data
        amount = invoice_details.get('amount') or 0.0
        description = invoice_details.get('description') or "Consulting Services"
        due_date_str = invoice_details.get('due_date') or (
            datetime.now() + timedelta(days=30)
        ).strftime("%Y-%m-%d")
        invoice_date_str = datetime.now().strftime("%Y-%m-%d")

        # Validate amount
        if amount <= 0:
            logger.warning(f"Invalid amount {amount}, using placeholder $100")
            amount = 100.0  # Placeholder for manual correction

        # Step 3: Create draft invoice via OdooClient
        invoice_result = odoo_client.create_invoice(
            partner_id=partner_id,
            invoice_date=invoice_date_str,
            due_date=due_date_str,
            description=description,
            amount=amount,
            currency="USD"
        )

        # Step 4: Log audit entry
        response_time_ms = int((time.time() - start_time) * 1000)
        log_audit_entry(
            operation="create_invoice",
            model="account.move",
            record_id=invoice_result['id'],
            success=True,
            response_time_ms=response_time_ms,
            odoo_move_id=invoice_result['id']
        )

        # Step 5: Return success result
        result = {
            'odoo_invoice_id': invoice_result['id'],
            'odoo_invoice_url': invoice_result['invoice_url'],
            'invoice_number': invoice_result['name'],
            'amount_total': invoice_result['amount_total'],
            'state': invoice_result['state'],
            'partner_id': partner_id,
            'partner_name': partner_name,
            'success': True,
            'error_message': None
        }

        logger.info(
            f"✓ Draft invoice created: {result['invoice_number']} "
            f"for {partner_name} (${result['amount_total']})"
        )
        return result

    except ValidationError as e:
        error_msg = f"Validation error: {e}"
        logger.error(error_msg)
        log_audit_entry(
            operation="create_invoice",
            model="account.move",
            success=False,
            error_message=str(e),
            response_time_ms=int((time.time() - start_time) * 1000)
        )
        return {'success': False, 'error_message': error_msg}

    except Exception as e:
        error_msg = f"Failed to create draft invoice: {e}"
        logger.error(error_msg, exc_info=True)
        log_audit_entry(
            operation="create_invoice",
            model="account.move",
            success=False,
            error_message=str(e),
            response_time_ms=int((time.time() - start_time) * 1000)
        )
        return {'success': False, 'error_message': error_msg}


def find_or_create_partner(
    odoo_client: OdooClient,
    client_name: Optional[str],
    sender_info: Optional[Dict[str, str]] = None
) -> tuple[Optional[int], Optional[str]]:
    """
    Find existing partner or create new one.

    Lookup priority:
    1. By email (if sender_info has email)
    2. By phone (if sender_info has phone)
    3. By name (fuzzy match)
    4. Create new partner if not found

    Args:
        odoo_client: OdooClient instance
        client_name: Extracted client name
        sender_info: Dict with email/phone/name

    Returns:
        tuple: (partner_id, partner_name) or (None, None) if failed
    """
    try:
        # Try email match first
        if sender_info and sender_info.get('email'):
            partner_id = partner_matcher.find_partner_by_email(
                odoo_client,
                sender_info['email']
            )
            if partner_id:
                partner = odoo_client.execute('res.partner', 'read', [partner_id], {'fields': ['name']})[0]
                logger.info(f"Found partner by email: {partner['name']} (ID: {partner_id})")
                return partner_id, partner['name']

        # Try phone match
        if sender_info and sender_info.get('phone'):
            partner_id = partner_matcher.find_partner_by_phone(
                odoo_client,
                sender_info['phone']
            )
            if partner_id:
                partner = odoo_client.execute('res.partner', 'read', [partner_id], {'fields': ['name']})[0]
                logger.info(f"Found partner by phone: {partner['name']} (ID: {partner_id})")
                return partner_id, partner['name']

        # Try name match (fuzzy)
        if client_name:
            additional_data = {}
            if sender_info:
                if sender_info.get('email'):
                    additional_data['email'] = sender_info['email']
                if sender_info.get('phone'):
                    additional_data['phone'] = sender_info['phone']

            partner_id = partner_matcher.fuzzy_match_partner(
                odoo_client,
                client_name,
                create_if_missing=True,
                additional_data=additional_data if additional_data else None
            )
            if partner_id:
                partner = odoo_client.execute('res.partner', 'read', [partner_id], {'fields': ['name']})[0]
                return partner_id, partner['name']

        # Fallback: create partner with sender name or "Unknown Client"
        fallback_name = (
            sender_info.get('name') if sender_info
            else client_name or "Unknown Client"
        )
        logger.warning(f"Creating new partner: {fallback_name}")
        partner_data = {'name': fallback_name, 'customer_rank': 1}
        if sender_info and sender_info.get('email'):
            partner_data['email'] = sender_info['email']
        if sender_info and sender_info.get('phone'):
            partner_data['phone'] = sender_info['phone']

        partner_id = odoo_client.execute('res.partner', 'create', partner_data)
        logger.info(f"Created new partner: {fallback_name} (ID: {partner_id})")
        return partner_id, fallback_name

    except Exception as e:
        logger.error(f"Failed to find/create partner: {e}", exc_info=True)
        return None, None
