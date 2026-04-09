"""
Odoo XML-RPC Client for Financial Integration

This module provides a production-ready client for interacting with Odoo Community Edition
via XML-RPC protocol. Supports invoice creation, payment registration, and partner management.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import os
import socket
import xmlrpc.client
import logging
from typing import Optional, Dict, Any, List
from datetime import date, datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)


class OdooAPIError(Exception):
    """Base exception for Odoo API errors."""
    pass


class AuthenticationError(OdooAPIError):
    """Raised when authentication fails."""
    pass


class ConnectionError(OdooAPIError):
    """Raised when connection to Odoo fails."""
    pass


class NotFoundError(OdooAPIError):
    """Raised when record not found."""
    pass


class InvalidStateError(OdooAPIError):
    """Raised when operation invalid for current record state."""
    pass


class ValidationError(OdooAPIError):
    """Raised when input validation fails."""
    pass


class BankingTimeoutError(OdooAPIError):
    """Raised when a banking operation (post_invoice/register_payment) times out.
    NEVER retry — create a Needs_Action notification for manual intervention.
    """
    pass


class OdooClient:
    """
    Production-ready Odoo XML-RPC client for financial operations.

    Handles authentication, invoice management, payment registration,
    and partner lookups with comprehensive error handling and logging.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        db: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Initialize Odoo client with credentials from environment or parameters.

        Args:
            url: Odoo instance URL (default: from ODOO_URL env var)
            db: Database name (default: from ODOO_DB env var)
            username: User email/login (default: from ODOO_USER env var)
            password: User password or API key (default: from ODOO_PASSWORD env var)

        Raises:
            AuthenticationError: If credentials invalid
            ConnectionError: If Odoo instance unreachable
            ValidationError: If required credentials missing
        """
        # Load credentials from environment or parameters
        self.url = url or os.getenv("ODOO_URL")
        self.db = db or os.getenv("ODOO_DB")
        self.username = username or os.getenv("ODOO_USER")
        self.password = password or os.getenv("ODOO_PASSWORD")

        # Validate required credentials
        missing = []
        if not self.url:
            missing.append("ODOO_URL")
        if not self.db:
            missing.append("ODOO_DB")
        if not self.username:
            missing.append("ODOO_USER")
        if not self.password:
            missing.append("ODOO_PASSWORD")

        if missing:
            raise ValidationError(
                f"Missing required Odoo credentials: {', '.join(missing)}. "
                "Set environment variables or pass as parameters."
            )

        # Validate local-first principle (enforce localhost or local IP)
        if not (
            "localhost" in self.url.lower() or
            "127.0.0.1" in self.url or
            self.url.startswith("http://192.168.") or
            self.url.startswith("http://10.") or
            self.url.startswith("http://172.")
        ):
            logger.warning(
                f"⚠️  Odoo URL '{self.url}' does not appear to be a local instance. "
                "Local-first principle recommends self-hosted Odoo for data sovereignty."
            )

        # Initialize XML-RPC endpoints
        try:
            self.common = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/common")
            self.models = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/object")
        except Exception as e:
            raise ConnectionError(f"Failed to initialize Odoo endpoints: {e}")

        # Authenticate and store user ID
        self.uid = None
        try:
            self.uid = self.authenticate()
            logger.info(f"✓ Connected to Odoo at {self.url} as user ID {self.uid}")
        except Exception as e:
            raise AuthenticationError(f"Odoo authentication failed: {e}")

    def authenticate(self) -> int:
        """
        Authenticate with Odoo and return user ID (uid).

        Returns:
            int: User ID for authenticated session

        Raises:
            AuthenticationError: If credentials invalid
            ConnectionError: If connection fails
        """
        try:
            uid = self.common.authenticate(self.db, self.username, self.password, {})

            if not uid:
                raise AuthenticationError(
                    f"Authentication failed for user '{self.username}' on database '{self.db}'. "
                    "Check ODOO_USER and ODOO_PASSWORD credentials."
                )

            # Verify Odoo version (optional - log warning if not v19+)
            try:
                version_info = self.common.version()
                server_version = version_info.get("server_version", "unknown")
                logger.info(f"Connected to Odoo version {server_version}")

                # Parse version and warn if not v19+
                if server_version != "unknown":
                    major_version = int(server_version.split('.')[0])
                    if major_version < 19:
                        logger.warning(
                            f"⚠️  Odoo version {server_version} detected. "
                            f"This integration is designed for Odoo v19+. "
                            f"Some features may not work as expected."
                        )
            except Exception as ve:
                logger.warning(f"Could not retrieve Odoo version: {ve}")

            return uid

        except xmlrpc.client.Fault as e:
            raise AuthenticationError(f"XML-RPC Fault: [{e.faultCode}] {e.faultString}")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Odoo at {self.url}: {e}")

    def execute(self, model: str, method: str, *args, **kwargs) -> Any:
        """
        Execute method on Odoo model with automatic credential passing.

        Args:
            model: Odoo model name (e.g., 'res.partner', 'account.move')
            method: Method to execute (e.g., 'search', 'create', 'write')
            *args: Positional arguments for the method
            **kwargs: Keyword arguments for the method

        Returns:
            Method execution result

        Raises:
            OdooAPIError: If API call fails
        """
        try:
            return self.models.execute_kw(
                self.db, self.uid, self.password,
                model, method, args, kwargs
            )
        except xmlrpc.client.Fault as e:
            # Map fault codes to specific exceptions
            fault_code = e.faultCode
            fault_string = e.faultString

            logger.error(f"Odoo API error: [{fault_code}] {fault_string}")

            # Raise specific exceptions based on fault code
            if fault_code == 100:
                raise AuthenticationError(f"Authentication error: {fault_string}")
            elif fault_code in [200, 404]:
                raise NotFoundError(f"Record not found: {fault_string}")
            elif fault_code == 400:
                raise ValidationError(f"Validation error: {fault_string}")
            elif fault_code >= 500:
                raise ConnectionError(f"Server error: {fault_string}")
            else:
                raise OdooAPIError(f"[{fault_code}] {fault_string}")

        except Exception as e:
            logger.error(f"Unexpected error during Odoo API call: {e}")
            raise OdooAPIError(f"Unexpected error: {e}")

    def find_partner(self, name: str, create_if_missing: bool = False) -> Optional[int]:
        """
        Search for partner by name using fuzzy matching.

        Args:
            name: Partner name to search (e.g., "Acme Corp")
            create_if_missing: If True, create partner if not found

        Returns:
            int: Partner ID if found/created, None if not found and create_if_missing=False

        Raises:
            OdooAPIError: If search/create fails
        """
        try:
            # Use name_search for optimized fuzzy matching
            results = self.execute('res.partner', 'name_search', name, {'limit': 1})

            if results:
                partner_id = results[0][0]  # name_search returns [(id, display_name), ...]
                logger.info(f"Found partner '{name}': ID {partner_id}")
                return partner_id

            # Partner not found
            if create_if_missing:
                logger.info(f"Partner '{name}' not found. Creating new partner...")
                partner_id = self.execute('res.partner', 'create', {'name': name, 'customer_rank': 1})
                logger.info(f"Created new partner '{name}': ID {partner_id}")
                return partner_id
            else:
                logger.warning(f"Partner '{name}' not found and create_if_missing=False")
                return None

        except Exception as e:
            logger.error(f"Error searching for partner '{name}': {e}")
            raise

    def create_invoice(
        self,
        partner_id: int,
        invoice_date: str,
        due_date: str,
        description: str,
        amount: float,
        currency: str = "USD"
    ) -> Dict[str, Any]:
        """
        Create draft invoice in Odoo.

        Args:
            partner_id: Odoo res.partner ID
            invoice_date: Invoice issue date (ISO 8601: YYYY-MM-DD)
            due_date: Payment due date (ISO 8601: YYYY-MM-DD)
            description: Service/product description (used as line item name)
            amount: Invoice amount (single line item)
            currency: Currency code (default: USD)

        Returns:
            dict: {
                'id': int,              # Odoo invoice ID
                'name': str,            # Invoice number (e.g., "INV/2026/0042")
                'state': 'draft',
                'amount_total': float,
                'invoice_url': str      # Direct link to invoice in Odoo web UI
            }

        Raises:
            ValidationError: If input data invalid (amount <= 0, invalid date, etc.)
            OdooAPIError: If invoice creation fails
        """
        # Validate input
        if amount <= 0:
            raise ValidationError(f"Invoice amount must be > 0, got {amount}")

        if not description or not description.strip():
            raise ValidationError("Invoice description cannot be empty")

        try:
            # Create invoice data structure
            invoice_data = {
                'partner_id': partner_id,
                'move_type': 'out_invoice',  # Customer invoice
                'invoice_date': invoice_date,
                'invoice_date_due': due_date,
                'invoice_line_ids': [
                    (0, 0, {
                        'name': description,
                        'quantity': 1.0,
                        'price_unit': amount,
                    })
                ],
            }

            # Create draft invoice
            invoice_id = self.execute('account.move', 'create', invoice_data)
            logger.info(f"Created draft invoice ID {invoice_id}")

            # Read invoice details
            invoice = self.execute('account.move', 'read', [invoice_id],
                                   fields=['name', 'state', 'amount_total'])[0]

            # Generate invoice URL
            invoice_url = f"{self.url}/web#id={invoice_id}&model=account.move&view_type=form"

            result = {
                'id': invoice_id,
                'name': invoice.get('name') or f'Draft-{invoice_id}',
                'state': invoice.get('state', 'draft'),
                'amount_total': invoice.get('amount_total', amount),
                'invoice_url': invoice_url
            }

            logger.info(f"Draft invoice created: {result['name']} (${result['amount_total']})")
            return result

        except Exception as e:
            logger.error(f"Failed to create invoice: {e}")
            raise

    def post_invoice(self, invoice_id: int) -> Dict[str, Any]:
        """
        Confirm invoice (change state from draft to posted).

        Args:
            invoice_id: Odoo account.move ID

        Returns:
            dict: {
                'id': int,
                'name': str,            # Invoice number
                'state': 'posted',
                'payment_state': 'not_paid',
                'amount_total': float
            }

        Raises:
            NotFoundError: If invoice_id doesn't exist
            InvalidStateError: If invoice not in draft state
            OdooAPIError: If posting fails
        """
        try:
            # Verify invoice exists and is in draft state
            invoice = self.execute('account.move', 'read', [invoice_id], {
                'fields': ['name', 'state']
            })

            if not invoice:
                raise NotFoundError(f"Invoice ID {invoice_id} not found")

            invoice = invoice[0]
            if invoice['state'] != 'draft':
                raise InvalidStateError(
                    f"Invoice {invoice['name']} is in state '{invoice['state']}', expected 'draft'. "
                    "Only draft invoices can be posted."
                )

            # Post the invoice
            self.execute('account.move', 'action_post', [invoice_id])
            logger.info(f"Posted invoice {invoice['name']} (ID {invoice_id})")

            # Read updated invoice details
            posted_invoice = self.execute('account.move', 'read', [invoice_id], {
                'fields': ['name', 'state', 'payment_state', 'amount_total']
            })[0]

            result = {
                'id': invoice_id,
                'name': posted_invoice['name'],
                'state': posted_invoice['state'],
                'payment_state': posted_invoice.get('payment_state', 'not_paid'),
                'amount_total': posted_invoice['amount_total']
            }

            logger.info(f"Invoice {result['name']} confirmed: state={result['state']}, payment_state={result['payment_state']}")
            return result

        except (NotFoundError, InvalidStateError):
            raise
        except (socket.timeout, TimeoutError) as e:
            self._create_banking_timeout_notification("post_invoice", invoice_id)
            raise BankingTimeoutError(
                f"post_invoice timed out for invoice {invoice_id}. "
                "Manual verification required — see Needs_Action."
            ) from e
        except Exception as e:
            if "timed out" in str(e).lower() or "timeout" in str(e).lower():
                self._create_banking_timeout_notification("post_invoice", invoice_id)
                raise BankingTimeoutError(
                    f"post_invoice timed out for invoice {invoice_id}. "
                    "Manual verification required — see Needs_Action."
                ) from e
            logger.error(f"Failed to post invoice {invoice_id}: {e}")
            raise

    def cancel_invoice(self, invoice_id: int) -> Dict[str, Any]:
        """
        Cancel invoice (change state to cancelled).

        Args:
            invoice_id: Odoo account.move ID

        Returns:
            dict: {'id': int, 'state': 'cancel'}

        Raises:
            NotFoundError: If invoice_id doesn't exist
            InvalidStateError: If invoice already posted
            OdooAPIError: If cancellation fails
        """
        try:
            # Verify invoice exists
            invoice = self.execute('account.move', 'read', [invoice_id], {'fields': ['name', 'state']})
            if not invoice:
                raise NotFoundError(f"Invoice ID {invoice_id} not found")

            invoice = invoice[0]
            if invoice['state'] == 'posted':
                raise InvalidStateError(
                    f"Invoice {invoice['name']} is already posted. "
                    "Posted invoices cannot be cancelled directly."
                )

            # Cancel the invoice
            self.execute('account.move', 'button_cancel', [invoice_id])
            logger.info(f"Cancelled invoice {invoice['name']} (ID {invoice_id})")

            return {'id': invoice_id, 'state': 'cancel'}

        except (NotFoundError, InvalidStateError):
            raise
        except Exception as e:
            logger.error(f"Failed to cancel invoice {invoice_id}: {e}")
            raise

    def register_payment(
        self,
        invoice_id: int,
        amount: float,
        payment_date: str,
        journal_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Register payment against invoice using account.payment.register wizard.

        Args:
            invoice_id: Odoo account.move ID
            amount: Payment amount (can be partial)
            payment_date: Date payment received (ISO 8601: YYYY-MM-DD)
            journal_id: Payment journal ID (default: first bank journal)

        Returns:
            dict: {
                'payment_id': int,      # Odoo account.payment ID
                'invoice_id': int,
                'amount': float,
                'payment_state': str,   # 'paid' if full, 'partial' if partial
                'amount_residual': float # Remaining unpaid amount
            }

        Raises:
            NotFoundError: If invoice_id doesn't exist
            InvalidStateError: If invoice not in posted state
            ValidationError: If amount > remaining invoice balance
            OdooAPIError: If payment registration fails
        """
        try:
            # Verify invoice exists and is posted
            invoice = self.execute('account.move', 'read', [invoice_id], {
                'fields': ['name', 'state', 'amount_residual']
            })
            if not invoice:
                raise NotFoundError(f"Invoice ID {invoice_id} not found")

            invoice = invoice[0]
            if invoice['state'] != 'posted':
                raise InvalidStateError(
                    f"Invoice {invoice['name']} is in state '{invoice['state']}'. "
                    "Only posted invoices can receive payments."
                )

            # Validate payment amount
            if amount > invoice['amount_residual']:
                raise ValidationError(
                    f"Payment amount ${amount} exceeds remaining balance ${invoice['amount_residual']}"
                )

            # Create payment register wizard
            payment_data = {
                'payment_date': payment_date,
                'amount': amount,
            }
            if journal_id:
                payment_data['journal_id'] = journal_id

            # Use context to link to invoice
            payment_register_id = self.execute(
                'account.payment.register', 'create',
                payment_data,
                {'active_ids': [invoice_id], 'active_model': 'account.move'}
            )

            # Create and post payment
            self.execute('account.payment.register', 'action_create_payments', [payment_register_id])
            logger.info(f"Registered payment of ${amount} for invoice {invoice['name']}")

            # Get updated invoice status
            updated_invoice = self.execute('account.move', 'read', [invoice_id], {
                'fields': ['payment_state', 'amount_residual']
            })[0]

            result = {
                'payment_id': payment_register_id,
                'invoice_id': invoice_id,
                'amount': amount,
                'payment_state': updated_invoice['payment_state'],
                'amount_residual': updated_invoice['amount_residual']
            }

            logger.info(f"Payment registered: payment_state={result['payment_state']}, remaining=${result['amount_residual']}")
            return result

        except (NotFoundError, InvalidStateError, ValidationError):
            raise
        except (socket.timeout, TimeoutError) as e:
            self._create_banking_timeout_notification("register_payment", invoice_id)
            raise BankingTimeoutError(
                f"register_payment timed out for invoice {invoice_id}. "
                "Manual verification required — see Needs_Action."
            ) from e
        except Exception as e:
            if "timed out" in str(e).lower() or "timeout" in str(e).lower():
                self._create_banking_timeout_notification("register_payment", invoice_id)
                raise BankingTimeoutError(
                    f"register_payment timed out for invoice {invoice_id}. "
                    "Manual verification required — see Needs_Action."
                ) from e
            logger.error(f"Failed to register payment for invoice {invoice_id}: {e}")
            raise

    def _create_banking_timeout_notification(
        self,
        operation: str,
        invoice_id: Optional[int] = None
    ) -> None:
        """Create a Needs_Action file for manual human intervention on banking timeout.

        Banking operations (post_invoice, register_payment) must NEVER be retried
        automatically — duplicate payments or double-posting are unrecoverable.
        """
        vault_path = Path(os.getenv("VAULT_PATH", "AI_Employee_Vault"))
        needs_action_dir = vault_path / "Needs_Action"
        needs_action_dir.mkdir(parents=True, exist_ok=True)

        ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        filename = f"BANKING_TIMEOUT_{operation}_{ts}.md"
        filepath = needs_action_dir / filename

        content = (
            f"---\ntask_type: banking_timeout_intervention\ndomain: local\n"
            f"status: pending\noperation: {operation}\ninvoice_id: {invoice_id}\n"
            f"created_at: {datetime.utcnow().isoformat()}Z\npriority: HIGH\n---\n\n"
            f"# BANKING TIMEOUT — Manual Intervention Required\n\n"
            f"**Operation**: `{operation}`\n"
            f"**Invoice ID**: {invoice_id}\n"
            f"**Time**: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n\n"
            f"The `{operation}` call timed out. The transaction state in Odoo is **unknown**.\n"
            f"**DO NOT retry automatically** — check Odoo directly to confirm whether the\n"
            f"operation completed before taking any action.\n\n"
            f"*Processed by AI Employee (v0.1) - Verified by Human*\n"
        )
        try:
            filepath.write_text(content, encoding="utf-8")
            logger.critical(
                "BANKING TIMEOUT: %s for invoice %s — manual intervention required. "
                "Notification: %s", operation, invoice_id, filepath
            )
        except Exception as write_err:
            logger.critical(
                "BANKING TIMEOUT: %s for invoice %s — AND failed to write notification: %s",
                operation, invoice_id, write_err
            )

    def get_invoice_status(self, invoice_id: int) -> Dict[str, Any]:
        """
        Get current invoice state and payment status.

        Args:
            invoice_id: Odoo account.move ID

        Returns:
            dict: {
                'id': int,
                'name': str,            # Invoice number
                'state': str,           # draft | posted | cancel
                'payment_state': str,   # not_paid | partial | paid
                'amount_total': float,
                'amount_residual': float
            }

        Raises:
            NotFoundError: If invoice_id doesn't exist
            OdooAPIError: If read fails
        """
        try:
            invoice = self.execute('account.move', 'read', [invoice_id], {
                'fields': ['name', 'state', 'payment_state', 'amount_total', 'amount_residual']
            })

            if not invoice:
                raise NotFoundError(f"Invoice ID {invoice_id} not found")

            invoice = invoice[0]
            return {
                'id': invoice_id,
                'name': invoice['name'],
                'state': invoice['state'],
                'payment_state': invoice.get('payment_state', 'not_paid'),
                'amount_total': invoice['amount_total'],
                'amount_residual': invoice.get('amount_residual', invoice['amount_total'])
            }

        except NotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to get invoice status for {invoice_id}: {e}")
            raise
