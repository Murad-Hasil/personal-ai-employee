#!/usr/bin/env python3
"""
Approval Listener - File System Watcher for Invoice Confirmations

Monitors the AI_Employee_Vault/Approved/ directory for INVOICE_APPROVAL_*.md files.
When detected, triggers the invoice confirmation workflow (Draft → Posted in Odoo).

HITL Safety: This watcher only activates AFTER human approval (file moved to /Approved/).
"""

import os
import re
import time
import logging
from pathlib import Path
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ApprovalListener(FileSystemEventHandler):
    """
    Watchdog file system event handler for invoice approval detection.

    Monitors: AI_Employee_Vault/Approved/
    Triggers on: INVOICE_APPROVAL_*.md files created/moved into directory
    Action: Orchestrates invoice confirmation workflow
    """

    # T053: Configure watched directory and file pattern
    WATCHED_DIR = "AI_Employee_Vault/Approved"
    FILE_PATTERN = r"^INVOICE_APPROVAL_.*\.md$"

    # T056: Debouncing configuration
    DEBOUNCE_SECONDS = 2
    READINESS_CHECK_INTERVAL = 1

    def __init__(self, vault_root: Optional[str] = None):
        """
        Initialize the approval listener.

        Args:
            vault_root: Root directory of the vault (defaults to AI_Employee_Vault)

        T053: Configure watched directory as AI_Employee_Vault/Approved/,
              set file pattern filter for INVOICE_APPROVAL_*.md
        """
        super().__init__()

        # Resolve vault root
        if vault_root is None:
            vault_root = os.path.join(os.getcwd(), "AI_Employee_Vault")

        self.vault_root = Path(vault_root)
        self.watched_directory = self.vault_root / "Approved"

        # Compile regex pattern for file matching
        self.file_pattern_regex = re.compile(self.FILE_PATTERN)

        # Tracking for debouncing
        self._processing_files = set()

        logger.info(f"ApprovalListener initialized - watching: {self.watched_directory}")

    def on_created(self, event):
        """
        Handle file creation events in /Approved directory.

        T054: Implement on_created() handler to detect file creation events
              (triggered when file moved from /Pending_Approval/ to /Approved/)

        T055: Add file pattern validation - verify filename matches
              INVOICE_APPROVAL_* pattern using regex, ignore other file types
        """
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        filename = file_path.name

        # T055: File pattern validation
        if not self.file_pattern_regex.match(filename):
            logger.debug(f"Ignoring non-approval file: {filename}")
            return

        # Prevent duplicate processing
        if file_path in self._processing_files:
            logger.debug(f"File already being processed: {filename}")
            return

        logger.info(f"Approval file detected: {filename}")
        self._processing_files.add(file_path)

        try:
            # T056: Debouncing logic - wait 2 seconds after file creation
            logger.debug(f"Waiting {self.DEBOUNCE_SECONDS}s for file stabilization...")
            time.sleep(self.DEBOUNCE_SECONDS)

            # T057: File readiness check - verify file is not being written
            if self._is_file_ready(file_path):
                logger.info(f"File ready for processing: {filename}")
                # T098: Call orchestrate_approval_workflow
                self.orchestrate_approval_workflow(file_path)
            else:
                logger.warning(f"File not stable after debounce: {filename}")

        finally:
            # Remove from processing set
            self._processing_files.discard(file_path)

    def _is_file_ready(self, file_path: Path) -> bool:
        """
        Verify file is not being written (check file size stable for 1 second).

        T057: Add file readiness check in approval_listener.py -
              verify file is not being written (check file size stable for 1 second)

        Args:
            file_path: Path to the file to check

        Returns:
            True if file is stable and ready, False otherwise
        """
        try:
            # Get initial size
            initial_size = file_path.stat().st_size

            # Wait for stability check interval
            time.sleep(self.READINESS_CHECK_INTERVAL)

            # Get final size
            final_size = file_path.stat().st_size

            # File is ready if size hasn't changed
            is_stable = (initial_size == final_size)

            if not is_stable:
                logger.debug(f"File size changed: {initial_size} -> {final_size} bytes")

            return is_stable

        except FileNotFoundError:
            logger.error(f"File disappeared during readiness check: {file_path}")
            return False
        except Exception as e:
            logger.error(f"Error checking file readiness: {e}")
            return False

    def start(self):
        """
        Start the approval listener observer.

        Returns:
            Observer instance
        """
        observer = Observer()
        observer.schedule(self, str(self.watched_directory), recursive=False)
        observer.start()
        logger.info(f"ApprovalListener started - monitoring: {self.watched_directory}")
        return observer

    def orchestrate_approval_workflow(self, file_path: Path) -> None:
        """
        Main workflow coordinator - wires all components together.

        T098: Implement orchestrate_approval_workflow() - main workflow coordinator function

        T099: Wire workflow steps:
              (1) parse YAML → (2) health check → (3) post_invoice →
              (4) move to /Done → (5) append invoice number →
              (6) update Bank_Transactions.md → (7) log confirmation

        T100: Add error routing - on any exception, call appropriate error handler
              (handle_invoice_not_found, handle_invalid_state, handle_odoo_connection_failure)

        T101: Implement transaction rollback logic - if vault update fails after
              post_invoice succeeds, log critical error (invoice posted but vault not updated)

        T102: Add workflow success notification - log "Invoice confirmation workflow
              completed successfully for #{invoice_id}"

        Args:
            file_path: Path to approval file in /Approved/ directory
        """
        import sys
        sys.path.append(str(Path(__file__).parent.parent))

        from utils.yaml_parser import parse_approval_file_safe
        from skills.execute_invoice_confirmation import execute_full_confirmation_workflow
        from utils.vault_state_manager import update_approval_file_with_confirmation
        from utils.bank_transactions_updater import update_transaction_with_confirmation
        from utils.odoo_error_handler import log_invoice_confirmation
        from skills.handle_confirmation_errors import ConfirmationErrorHandler
        from datetime import datetime

        error_handler = ConfirmationErrorHandler(vault_root=str(self.vault_root))

        try:
            # T099 Step 1: Parse YAML
            logger.info(f"Step 1/7: Parsing approval file: {file_path.name}")
            parse_result = parse_approval_file_safe(file_path)

            if parse_result['status'] != 'success':
                logger.error(f"YAML parsing failed: {parse_result['error_message']}")
                # Move to /Needs_Action/ with error report
                error_handler._move_to_needs_action(file_path)
                return

            odoo_invoice_id = parse_result['odoo_invoice_id']
            task_id = parse_result['task_id']
            metadata = parse_result['metadata']
            client_name = metadata.get('client_name', 'Unknown')
            amount = metadata.get('amount', 0.0)

            logger.info(f"Parsed invoice ID: {odoo_invoice_id}, client: {client_name}")

            # T099 Steps 2-3: Health check + Confirm invoice
            logger.info(f"Step 2-3/7: Executing invoice confirmation workflow...")
            confirmation_result = execute_full_confirmation_workflow(odoo_invoice_id)

            if not confirmation_result['success']:
                # T100: Error routing
                error_type = confirmation_result.get('error_type')

                logger.error(f"Confirmation failed: {error_type} - {confirmation_result.get('error')}")

                if error_type == 'not_found':
                    error_handler.handle_invoice_not_found(
                        approval_file_path=file_path,
                        odoo_invoice_id=odoo_invoice_id,
                        client_name=client_name
                    )
                elif error_type == 'invalid_state':
                    error_handler.handle_invalid_state(
                        approval_file_path=file_path,
                        odoo_invoice_id=odoo_invoice_id,
                        current_state=confirmation_result.get('current_state', 'unknown'),
                        client_name=client_name
                    )
                elif error_type == 'connection_error':
                    retry_result = error_handler.handle_odoo_connection_failure(
                        approval_file_path=file_path,
                        odoo_invoice_id=odoo_invoice_id,
                        retry_count=0,
                        error_message=confirmation_result.get('error', 'Connection failed')
                    )
                    # Note: Retry logic would be implemented in watchdog loop
                    logger.info(f"Connection failure handling: {retry_result}")
                else:
                    logger.error(f"Unknown error type: {error_type}")
                    error_handler._move_to_needs_action(file_path)

                return

            invoice_number = confirmation_result['invoice_number']
            confirmed_at = datetime.utcnow().isoformat() + "Z"

            logger.info(f"Invoice confirmed: {invoice_number}")

            # T101: Transaction rollback logic - if any vault update fails, log critical error
            try:
                # T099 Step 4-5: Move to /Done/ + append invoice number
                logger.info(f"Step 4-5/7: Updating vault state...")
                done_file_path = update_approval_file_with_confirmation(
                    approved_file_path=file_path,
                    invoice_number=invoice_number,
                    confirmed_at=confirmed_at,
                    vault_root=str(self.vault_root)
                )

                logger.info(f"File updated and moved to /Done/: {done_file_path.name}")

                # T099 Step 6: Update Bank_Transactions.md
                logger.info(f"Step 6/7: Updating Bank_Transactions.md...")
                bank_update_success = update_transaction_with_confirmation(
                    transactions_file="Bank_Transactions.md",
                    odoo_invoice_id=odoo_invoice_id,
                    invoice_number=invoice_number,
                    confirmation_timestamp=confirmed_at,
                    vault_root=str(self.vault_root)
                )

                if bank_update_success:
                    logger.info("Bank_Transactions.md updated successfully")
                else:
                    logger.warning(f"No transaction found in Bank_Transactions.md for invoice #{odoo_invoice_id}")

                # T099 Step 7: Log confirmation
                logger.info(f"Step 7/7: Logging confirmation to audit log...")
                log_invoice_confirmation(
                    odoo_invoice_id=odoo_invoice_id,
                    invoice_number=invoice_number,
                    client_name=client_name,
                    amount=amount,
                    vault_file_path=str(done_file_path),
                    task_id=task_id,
                    vault_path=str(self.vault_root)
                )

                # T102: Workflow success notification
                success_message = (
                    f"Invoice confirmation workflow completed successfully for #{odoo_invoice_id} → "
                    f"{invoice_number} (client: {client_name}, amount: {amount})"
                )
                logger.info(success_message)

            except Exception as vault_error:
                # T101: Critical error - invoice posted but vault not updated
                critical_message = (
                    f"CRITICAL: Invoice #{odoo_invoice_id} posted in Odoo ({invoice_number}) "
                    f"but vault update failed: {vault_error}"
                )
                logger.critical(critical_message, exc_info=True)

                # Log to special critical errors file
                critical_log_file = self.vault_root / "Logs" / "critical-errors.log"
                critical_log_file.parent.mkdir(parents=True, exist_ok=True)

                with open(critical_log_file, 'a') as f:
                    f.write(f"[{datetime.utcnow().isoformat()}Z] {critical_message}\n")

                raise  # Re-raise to ensure visibility

        except Exception as e:
            logger.error(f"Workflow orchestration failed: {e}", exc_info=True)
            # Move to /Needs_Action/ for manual review
            error_handler._move_to_needs_action(file_path)

    def stop(self):
        """
        T106: Implement graceful shutdown - stop() method to cleanly
              terminate watchdog observer, flush pending logs
        """
        logger.info("ApprovalListener stopping - flushing logs...")
        # Flush any remaining log entries
        for handler in logger.handlers:
            handler.flush()
        logger.info("ApprovalListener stopped gracefully")


if __name__ == "__main__":
    # Simple test harness
    listener = ApprovalListener()
    observer = listener.start()

    try:
        logger.info("ApprovalListener running - press Ctrl+C to stop")
        observer.join()
    except KeyboardInterrupt:
        observer.stop()
        listener.stop()
        logger.info("ApprovalListener stopped")
