"""
Odoo Error Handling and Notification Utilities

Maps fault codes to exceptions, generates error notifications,
and provides structured audit logging.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def map_fault_code(fault_code: int) -> str:
    """
    Map Odoo XML-RPC fault code to error category.

    Args:
        fault_code: Fault code from xmlrpc.client.Fault

    Returns:
        str: Error category (Auth, NotFound, BadRequest, ServerError, Unknown)
    """
    # TODO: T020 - Implement fault code mapping
    fault_map = {
        100: "AuthenticationError",
        200: "NotFoundError",
        400: "BadRequestError",
        404: "NotFoundError",
        500: "ServerError",
        502: "ServerError",
        503: "ServerError",
        504: "ServerError",
    }
    return fault_map.get(fault_code, "UnknownError")


def create_error_notification(
    error_type: str,
    error_message: str,
    context: Optional[Dict[str, Any]] = None,
    vault_path: str = None
) -> str:
    """
    Generate error notification file in /Needs_Action/.

    Args:
        error_type: Error category (e.g., "SESSION_EXPIRED", "INVOICE_MISSING")
        error_message: Human-readable error description
        context: Additional context (invoice_id, operation, etc.)
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)

    Returns:
        str: Path to created notification file

    Raises:
        IOError: If file creation fails
    """
    import os
    from pathlib import Path

    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault")

    needs_action_dir = Path(vault_path) / "Needs_Action"
    needs_action_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename with timestamp
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{error_type}_{timestamp}.md"
    filepath = needs_action_dir / filename

    # Create notification content
    content = f"""---
type: error_notification
error_type: {error_type}
timestamp: {datetime.utcnow().isoformat()}Z
context: {json.dumps(context or {}, indent=2)}
---

# ⚠️  Odoo Integration Error: {error_type}

**Error**: {error_message}

**Time**: {datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")}

## Context

{json.dumps(context or {}, indent=2)}

## Next Steps

1. Review the error details above
2. Check the Odoo integration log: `/Logs/odoo-integration.log`
3. Verify Odoo credentials in `.env` file
4. Ensure Odoo instance is running and accessible

## Resolution

Once the issue is resolved, you can safely delete this notification file.
"""

    # Write notification file
    try:
        with open(filepath, 'w') as f:
            f.write(content)
        logger.info(f"Created error notification: {filepath}")
        return str(filepath)
    except Exception as e:
        logger.error(f"Failed to create error notification: {e}")
        raise IOError(f"Failed to create error notification: {e}")


def log_audit_entry(
    operation: str,
    model: str,
    record_id: Optional[int] = None,
    success: bool = True,
    error_message: Optional[str] = None,
    response_time_ms: Optional[int] = None,
    odoo_move_id: Optional[int] = None,
    odoo_payment_id: Optional[int] = None,
    vault_path: str = None
) -> None:
    """
    Log structured audit entry to odoo-integration.log.

    Args:
        operation: Operation type (e.g., "create_invoice", "register_payment")
        model: Odoo model name (e.g., "account.move", "res.partner")
        record_id: Odoo record ID
        success: Whether operation succeeded
        error_message: Error description if failed
        response_time_ms: API response time in milliseconds
        odoo_move_id: Invoice ID (for payment operations)
        odoo_payment_id: Payment ID (for payment operations)
        vault_path: Path to AI_Employee_Vault (default: from env VAULT_PATH)
    """
    import os
    from pathlib import Path

    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", "/home/brownie/projects/personal-ai-employee/AI_Employee_Vault")

    log_file = Path(vault_path) / "Logs" / "odoo-integration.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Create log entry
    log_entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "operation": operation,
        "model": model,
        "record_id": record_id,
        "success": success,
        "error_message": error_message,
        "response_time_ms": response_time_ms,
        "odoo_move_id": odoo_move_id,
        "odoo_payment_id": odoo_payment_id,
    }

    # Write as JSON line (append mode)
    try:
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
        logger.debug(f"Logged audit entry: {operation} on {model} (success={success})")
    except Exception as e:
        logger.error(f"Failed to write audit log: {e}")


def log_invoice_confirmation(
    odoo_invoice_id: int,
    invoice_number: str,
    client_name: str,
    amount: float,
    vault_file_path: str,
    task_id: str,
    vault_path: str = None
) -> None:
    """
    Log invoice confirmation event to odoo-integration.log.

    T078: Implement log_invoice_confirmation() - append JSON line to
          AI_Employee_Vault/Logs/odoo-integration.log

    T079: Define log entry schema for confirmation -
          {timestamp, event='invoice_confirmed', odoo_invoice_id, invoice_number,
          client_name, amount, previous_state='draft', new_state='posted',
          vault_file_path, task_id}

    T080: Add log rotation check - if log file > 100MB, rotate to
          odoo-integration.log.1 and start new file

    T081: Implement structured error logging - include stack traces for exceptions,
          sanitize sensitive data (no passwords/API keys)

    Args:
        odoo_invoice_id: Odoo invoice ID
        invoice_number: Final invoice number (e.g., "INV/2026/0002")
        client_name: Client/partner name
        amount: Invoice amount
        vault_file_path: Path to approval file in vault
        task_id: Task ID linking vault to Odoo
        vault_path: Path to vault root (optional)
    """
    import os
    import shutil
    from pathlib import Path

    if vault_path is None:
        vault_path = os.getenv("VAULT_PATH", os.path.join(os.getcwd(), "AI_Employee_Vault"))

    log_file = Path(vault_path) / "Logs" / "odoo-integration.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # T080: Check for log rotation (if file > 100MB)
    try:
        if log_file.exists():
            file_size_mb = log_file.stat().st_size / (1024 * 1024)
            if file_size_mb > 100:
                # Rotate log file
                rotated_log = log_file.with_suffix('.log.1')
                if rotated_log.exists():
                    rotated_log.unlink()  # Remove old rotation
                shutil.move(str(log_file), str(rotated_log))
                logger.info(f"Rotated log file: {log_file.name} → {rotated_log.name}")
    except Exception as e:
        logger.warning(f"Log rotation check failed: {e}")

    # T079: Define log entry schema
    log_entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "event": "invoice_confirmed",
        "odoo_invoice_id": odoo_invoice_id,
        "invoice_number": invoice_number,
        "client_name": client_name,
        "amount": float(amount),  # Ensure JSON serializable
        "previous_state": "draft",
        "new_state": "posted",
        "vault_file_path": str(vault_file_path),
        "task_id": str(task_id)
    }

    # T081: Structured logging with sanitization (no sensitive data)
    # Note: Already sanitized - no passwords/API keys in this data
    try:
        # T078: Append JSON line to log file
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry) + '\n')

        logger.info(
            f"Invoice confirmation logged: #{odoo_invoice_id} → {invoice_number} "
            f"(client: {client_name}, amount: {amount})"
        )

    except Exception as e:
        # T081: Include stack traces for exceptions
        logger.error(f"Failed to write invoice confirmation log: {e}", exc_info=True)
        raise
