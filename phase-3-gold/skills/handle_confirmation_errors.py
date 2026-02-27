#!/usr/bin/env python3
"""
Handle Confirmation Errors - Error Handling for Invoice Confirmation Workflow

Provides graceful error handling for invoice confirmation failures:
- Missing invoices in Odoo (deleted before confirmation)
- Invalid invoice states (already posted/cancelled)
- Odoo connection failures (with retry logic)

All errors generate clear notifications in /Needs_Action/ for user review.
"""

import os
import shutil
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class ConfirmationErrorHandler:
    """
    Centralized error handler for invoice confirmation workflow.

    Manages error routing, retry logic, and error notification generation.
    """

    def __init__(self, vault_root: Optional[str] = None):
        """Initialize error handler with vault root directory."""
        if vault_root is None:
            vault_root = os.path.join(os.getcwd(), "AI_Employee_Vault")

        self.vault_root = Path(vault_root)
        self.needs_action_dir = self.vault_root / "Needs_Action"
        self.approved_dir = self.vault_root / "Approved"

        # Ensure directories exist
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        self.approved_dir.mkdir(parents=True, exist_ok=True)

    def handle_invoice_not_found(
        self,
        approval_file_path: str | Path,
        odoo_invoice_id: int,
        client_name: str = "Unknown"
    ) -> None:
        """
        Handle NotFoundError - invoice deleted in Odoo before confirmation.

        T089: Implement handle_invoice_not_found() - triggered when
              OdooClient.get_invoice_status() raises NotFoundError

        T090: Create error notification in AI_Employee_Vault/Needs_Action/
              ERROR_odoo_invoice_missing_{invoice_id}.md with explanation

        T091: Implement move_to_needs_action() - move approval file from /Approved/
              back to /Needs_Action/ (not /Done/) to allow user to investigate

        Args:
            approval_file_path: Path to approval file in /Approved/
            odoo_invoice_id: Missing invoice ID
            client_name: Client name for error message context
        """
        approval_file_path = Path(approval_file_path)

        # T090: Create error notification
        error_file = self.needs_action_dir / f"ERROR_odoo_invoice_missing_{odoo_invoice_id}.md"

        error_content = f"""---
type: error
error_category: invoice_not_found
odoo_invoice_id: {odoo_invoice_id}
client_name: "{client_name}"
created_at: "{datetime.utcnow().isoformat()}Z"
severity: high
requires_action: true
---

# Invoice Missing Error

## Problem

Invoice #{odoo_invoice_id} was deleted in Odoo before confirmation could be completed.

**Client**: {client_name}
**Invoice ID**: {odoo_invoice_id}
**Detected**: {datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}

## Possible Causes

1. Invoice was manually deleted in Odoo UI
2. Invoice was cancelled/voided in Odoo
3. Database inconsistency or sync issue

## Resolution Steps

1. **Check Odoo**: Log into Odoo and search for invoice #{odoo_invoice_id}
   - Check if it's in "Cancelled" state
   - Check Odoo trash/deleted records

2. **Recreate Invoice** (if needed):
   - Review original approval file: `{approval_file_path.name}`
   - Create new draft invoice in Odoo with same details
   - Update approval file with new `odoo_invoice_id`

3. **Retry Confirmation**:
   - Move updated approval file back to `/Approved/` directory
   - System will automatically retry confirmation

## Related Files

- Approval file: `Needs_Action/{approval_file_path.name}`
- This error report: `Needs_Action/{error_file.name}`
"""

        try:
            error_file.write_text(error_content, encoding='utf-8')
            logger.info(f"Created error notification: {error_file.name}")
        except Exception as e:
            logger.error(f"Failed to create error notification: {e}")

        # T091: Move approval file to /Needs_Action/ for investigation
        self._move_to_needs_action(approval_file_path)

    def handle_invalid_state(
        self,
        approval_file_path: str | Path,
        odoo_invoice_id: int,
        current_state: str,
        client_name: str = "Unknown"
    ) -> None:
        """
        Handle InvalidStateError - invoice not in 'draft' state.

        T092: Implement handle_invalid_state() - triggered when invoice
              state != 'draft' (already posted or cancelled)

        T093: Create error notification ERROR_odoo_post_failed_{invoice_id}.md
              explaining "Invoice is in state '{current_state}' - can only confirm drafts"

        Args:
            approval_file_path: Path to approval file
            odoo_invoice_id: Invoice ID
            current_state: Current invoice state in Odoo
            client_name: Client name
        """
        approval_file_path = Path(approval_file_path)

        # T093: Create error notification
        error_file = self.needs_action_dir / f"ERROR_odoo_post_failed_{odoo_invoice_id}.md"

        error_content = f"""---
type: error
error_category: invalid_state
odoo_invoice_id: {odoo_invoice_id}
current_state: "{current_state}"
expected_state: "draft"
client_name: "{client_name}"
created_at: "{datetime.utcnow().isoformat()}Z"
severity: medium
requires_action: true
---

# Invoice Confirmation Failed - Invalid State

## Problem

Invoice #{odoo_invoice_id} is in state **'{current_state}'** - can only confirm invoices in 'draft' state.

**Client**: {client_name}
**Invoice ID**: {odoo_invoice_id}
**Current State**: {current_state}
**Expected State**: draft

## Possible Causes

1. **Already Posted**: Invoice was already confirmed (state='posted')
   - This is normal if invoice was manually confirmed in Odoo
   - No action needed - invoice is already official

2. **Cancelled**: Invoice was cancelled/voided (state='cancel')
   - Cannot confirm cancelled invoices
   - Must create new draft invoice

## Resolution Steps

### If State = 'posted' (Already Confirmed)
- Invoice is already official in Odoo
- Update vault records to reflect posted status
- Move approval file to `/Done/` manually
- No further action needed

### If State = 'cancel' (Cancelled)
1. Review reason for cancellation in Odoo
2. If invoice should be recreated:
   - Create new draft invoice in Odoo
   - Update approval file with new `odoo_invoice_id`
   - Move back to `/Approved/` for retry

3. If cancellation was correct:
   - Move approval file to `/Done/` with notes
   - Mark as cancelled in Bank_Transactions.md

## Related Files

- Approval file: `Needs_Action/{approval_file_path.name}`
- This error report: `Needs_Action/{error_file.name}`
"""

        try:
            error_file.write_text(error_content, encoding='utf-8')
            logger.info(f"Created error notification: {error_file.name}")
        except Exception as e:
            logger.error(f"Failed to create error notification: {e}")

        # Move to /Needs_Action/
        self._move_to_needs_action(approval_file_path)

    def handle_odoo_connection_failure(
        self,
        approval_file_path: str | Path,
        odoo_invoice_id: int,
        retry_count: int = 0,
        max_retries: int = 3,
        error_message: str = "Connection failed"
    ) -> Dict[str, Any]:
        """
        Handle Odoo connection failures with retry logic.

        T094: Implement handle_odoo_connection_failure() - triggered on
              ConnectionError or timeout during post_invoice()

        T095: Create retry notification RETRY_odoo_offline_{invoice_id}.md
              explaining "Odoo connection failed - approval file remains in
              /Approved/ for automatic retry"

        T096: Implement retry queue logic - if ConnectionError, keep file in
              /Approved/, add to retry queue with exponential backoff (5s, 15s, 30s)

        T097: Add max retry limit - after 3 failed connection attempts, move
              file to /Needs_Action/ with ERROR_max_retries_exceeded.md

        Args:
            approval_file_path: Path to approval file
            odoo_invoice_id: Invoice ID
            retry_count: Current retry attempt (0-based)
            max_retries: Maximum retry attempts
            error_message: Error description

        Returns:
            Dict with retry decision: {should_retry, wait_seconds, action}
        """
        approval_file_path = Path(approval_file_path)

        # T096-T097: Retry logic with exponential backoff
        if retry_count < max_retries:
            # T096: Calculate backoff time (5s, 15s, 30s)
            backoff_times = [5, 15, 30]
            wait_seconds = backoff_times[min(retry_count, len(backoff_times) - 1)]

            # T095: Create retry notification
            retry_file = self.needs_action_dir / f"RETRY_odoo_offline_{odoo_invoice_id}_attempt{retry_count + 1}.md"

            retry_content = f"""---
type: retry_notification
error_category: connection_failure
odoo_invoice_id: {odoo_invoice_id}
retry_attempt: {retry_count + 1}
max_retries: {max_retries}
next_retry_in_seconds: {wait_seconds}
created_at: "{datetime.utcnow().isoformat()}Z"
severity: low
requires_action: false
---

# Odoo Connection Retry Notification

## Status

Odoo connection failed during invoice confirmation. System will automatically retry.

**Invoice ID**: {odoo_invoice_id}
**Retry Attempt**: {retry_count + 1} of {max_retries}
**Next Retry**: In {wait_seconds} seconds
**Error**: {error_message}

## Automatic Retry

The approval file remains in `/Approved/` directory for automatic retry.
No manual action required unless this persists after {max_retries} attempts.

## If Retries Fail

After {max_retries} failed attempts, the file will be moved to `/Needs_Action/`
and you'll need to manually check Odoo connectivity.
"""

            try:
                retry_file.write_text(retry_content, encoding='utf-8')
                logger.info(f"Created retry notification: {retry_file.name}")
            except Exception as e:
                logger.error(f"Failed to create retry notification: {e}")

            logger.warning(
                f"Connection failure for invoice #{odoo_invoice_id} - "
                f"retry {retry_count + 1}/{max_retries} in {wait_seconds}s"
            )

            return {
                'should_retry': True,
                'wait_seconds': wait_seconds,
                'action': 'retry',
                'retry_count': retry_count + 1
            }

        else:
            # T097: Max retries exceeded - move to /Needs_Action/
            error_file = self.needs_action_dir / f"ERROR_max_retries_exceeded_{odoo_invoice_id}.md"

            error_content = f"""---
type: error
error_category: max_retries_exceeded
odoo_invoice_id: {odoo_invoice_id}
total_attempts: {max_retries}
created_at: "{datetime.utcnow().isoformat()}Z"
severity: high
requires_action: true
---

# Maximum Retries Exceeded

## Problem

Failed to confirm invoice #{odoo_invoice_id} after {max_retries} connection attempts.

**Invoice ID**: {odoo_invoice_id}
**Total Attempts**: {max_retries}
**Last Error**: {error_message}

## Likely Causes

1. **Odoo Server Offline**: Odoo instance not running
2. **Network Issues**: Firewall or network connectivity problems
3. **Configuration Error**: Incorrect ODOO_URL in .env file
4. **Database Issues**: Odoo database unavailable

## Resolution Steps

1. **Check Odoo Status**:
   ```bash
   curl http://localhost:8069/web/database/selector
   ```
   - Should return Odoo web interface
   - If not, start Odoo server

2. **Verify Configuration**:
   - Check `.env` file for correct ODOO_URL, ODOO_DB, credentials
   - Test connection manually

3. **Manual Confirmation**:
   - If Odoo is unavailable, confirm invoice manually in Odoo UI
   - Update approval file with confirmation details
   - Move to `/Done/` directory

4. **Retry After Fix**:
   - Once Odoo is back online
   - Move approval file from `/Needs_Action/` back to `/Approved/`
   - System will retry confirmation

## Related Files

- Approval file: `Needs_Action/{approval_file_path.name}`
- This error report: `Needs_Action/{error_file.name}`
"""

            try:
                error_file.write_text(error_content, encoding='utf-8')
                logger.error(f"Max retries exceeded for invoice #{odoo_invoice_id} - created error report")
            except Exception as e:
                logger.error(f"Failed to create error notification: {e}")

            # Move to /Needs_Action/
            self._move_to_needs_action(approval_file_path)

            return {
                'should_retry': False,
                'wait_seconds': 0,
                'action': 'move_to_needs_action',
                'retry_count': max_retries
            }

    def _move_to_needs_action(self, file_path: str | Path) -> None:
        """
        T091: Move file from /Approved/ to /Needs_Action/.

        Args:
            file_path: Path to file in /Approved/ directory
        """
        file_path = Path(file_path)

        if not file_path.exists():
            logger.warning(f"File not found for move to /Needs_Action/: {file_path}")
            return

        try:
            destination = self.needs_action_dir / file_path.name
            shutil.move(str(file_path), str(destination))
            logger.info(f"Moved file to /Needs_Action/: {file_path.name}")
        except Exception as e:
            logger.error(f"Failed to move file to /Needs_Action/: {e}")


if __name__ == "__main__":
    # Test harness
    import sys

    logging.basicConfig(level=logging.INFO)
    handler = ConfirmationErrorHandler()

    if len(sys.argv) > 2:
        error_type = sys.argv[1]
        invoice_id = int(sys.argv[2])

        if error_type == "not_found":
            handler.handle_invoice_not_found(
                approval_file_path=f"AI_Employee_Vault/Approved/INVOICE_APPROVAL_test_{invoice_id}.md",
                odoo_invoice_id=invoice_id,
                client_name="Test Client"
            )
        elif error_type == "invalid_state":
            handler.handle_invalid_state(
                approval_file_path=f"AI_Employee_Vault/Approved/INVOICE_APPROVAL_test_{invoice_id}.md",
                odoo_invoice_id=invoice_id,
                current_state="posted",
                client_name="Test Client"
            )
        elif error_type == "connection":
            result = handler.handle_odoo_connection_failure(
                approval_file_path=f"AI_Employee_Vault/Approved/INVOICE_APPROVAL_test_{invoice_id}.md",
                odoo_invoice_id=invoice_id,
                retry_count=0
            )
            print(f"Retry decision: {result}")
    else:
        print("Usage: python handle_confirmation_errors.py <error_type> <invoice_id>")
        print("  error_type: not_found | invalid_state | connection")
