#!/usr/bin/env python3
"""
Integration Tests for Invoice Approval Workflow (T107-T108)

Tests the complete end-to-end workflow:
1. Success path: /Approved → Odoo Posted → /Done
2. Error scenarios: missing invoice, invalid state, Odoo offline

Usage:
    python tests/orchestrator/test_approval_workflow.py
"""

import os
import sys
import time
import shutil
import tempfile
import unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, MagicMock

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from phase-3-gold.watchers.approval_listener import ApprovalListener
from phase-3-gold.orchestrator.odoo_client import OdooClient, NotFoundError, InvalidStateError, ConnectionError


class TestApprovalWorkflowSuccess(unittest.TestCase):
    """
    T107: Integration test for success path.

    Test Scenario:
    1. Create mock approval file in /Approved/
    2. Trigger workflow
    3. Verify: invoice posted, file in /Done/, Bank_Transactions.md updated
    """

    def setUp(self):
        """Set up test vault environment"""
        self.test_vault = Path(tempfile.mkdtemp(prefix="test_vault_"))

        # Create required directories
        (self.test_vault / "Approved").mkdir(parents=True)
        (self.test_vault / "Done").mkdir(parents=True)
        (self.test_vault / "Needs_Action").mkdir(parents=True)
        (self.test_vault / "Logs").mkdir(parents=True)

        # Create mock Bank_Transactions.md
        self.bank_transactions_file = self.test_vault / "Bank_Transactions.md"
        self.bank_transactions_file.write_text("""---
last_sync: 2026-02-23T10:00:00Z
---

# Bank Transactions

| Transaction ID | Date | Amount | Category | Description | Synced | Odoo Entry ID | Error |
|----------------|------|--------|----------|-------------|--------|---------------|-------|
| TXN-001 | 2026-02-20 | 1000.00 | Income | Test payment | pending | 100 |  |
""")

    def tearDown(self):
        """Clean up test vault"""
        if self.test_vault.exists():
            shutil.rmtree(self.test_vault)

    @patch('phase-3-gold.watchers.approval_listener.execute_full_confirmation_workflow')
    def test_success_workflow(self, mock_confirm):
        """
        Test complete success path:
        - Approval file detected in /Approved/
        - Invoice confirmed in Odoo (mock)
        - File moved to /Done/ with invoice number appended
        - Bank_Transactions.md updated
        - Audit log created
        """
        # Mock successful confirmation
        mock_confirm.return_value = {
            'success': True,
            'invoice_number': 'INV/2026/0042',
            'state': 'posted'
        }

        # Create approval file
        approval_file = self.test_vault / "Approved" / "INVOICE_APPROVAL_test_001.md"
        approval_content = f"""---
type: invoice_approval
odoo_invoice_id: 100
task_id: "TEST-001"
client_name: "Test Client"
amount: 1000.00
odoo_invoice_url: "http://localhost:8069/web#id=100&model=account.move"
---

# Invoice Approval Request

Please confirm invoice for Test Client.
"""
        approval_file.write_text(approval_content)

        # Initialize listener
        listener = ApprovalListener(vault_root=str(self.test_vault))

        # Trigger workflow
        listener.orchestrate_approval_workflow(approval_file)

        # Wait for async operations
        time.sleep(1)

        # Verify file moved to /Done/
        done_file = self.test_vault / "Done" / "INVOICE_APPROVAL_test_001.md"
        self.assertTrue(done_file.exists(), "File should be moved to /Done/")
        self.assertFalse(approval_file.exists(), "File should no longer be in /Approved/")

        # Verify invoice number appended
        done_content = done_file.read_text()
        self.assertIn("INV/2026/0042", done_content, "Invoice number should be appended")
        self.assertIn("## Confirmation", done_content, "Confirmation section should be added")

        # Verify Bank_Transactions.md updated
        bank_content = self.bank_transactions_file.read_text()
        self.assertIn("100 (INV/2026/0042)", bank_content, "Odoo Entry ID should be updated with invoice number")

        # Verify audit log created
        audit_log = self.test_vault / "Logs" / "odoo-integration.log"
        self.assertTrue(audit_log.exists(), "Audit log should be created")


class TestApprovalWorkflowErrors(unittest.TestCase):
    """
    T108: Error scenario tests.

    Test Scenarios:
    1. Missing invoice (NotFoundError)
    2. Invalid state (already posted/cancelled)
    3. Odoo offline (ConnectionError)
    """

    def setUp(self):
        """Set up test vault environment"""
        self.test_vault = Path(tempfile.mkdtemp(prefix="test_vault_err_"))

        # Create required directories
        (self.test_vault / "Approved").mkdir(parents=True)
        (self.test_vault / "Done").mkdir(parents=True)
        (self.test_vault / "Needs_Action").mkdir(parents=True)
        (self.test_vault / "Logs").mkdir(parents=True)

    def tearDown(self):
        """Clean up test vault"""
        if self.test_vault.exists():
            shutil.rmtree(self.test_vault)

    @patch('phase-3-gold.watchers.approval_listener.execute_full_confirmation_workflow')
    def test_missing_invoice(self, mock_confirm):
        """
        Test error handling when invoice doesn't exist in Odoo.

        Expected behavior:
        - File moved to /Needs_Action/
        - ERROR_odoo_invoice_missing_{id}.md created
        - Invoice NOT posted
        """
        # Mock invoice not found
        mock_confirm.return_value = {
            'success': False,
            'error_type': 'not_found',
            'error': 'Invoice #999 not found in Odoo'
        }

        # Create approval file
        approval_file = self.test_vault / "Approved" / "INVOICE_APPROVAL_missing.md"
        approval_content = """---
type: invoice_approval
odoo_invoice_id: 999
task_id: "TEST-MISSING"
client_name: "Missing Client"
amount: 500.00
odoo_invoice_url: "http://localhost:8069/web#id=999&model=account.move"
---

# Missing Invoice Test
"""
        approval_file.write_text(approval_content)

        # Initialize listener
        listener = ApprovalListener(vault_root=str(self.test_vault))

        # Trigger workflow
        listener.orchestrate_approval_workflow(approval_file)

        # Wait for async operations
        time.sleep(1)

        # Verify file moved to /Needs_Action/
        needs_action_file = self.test_vault / "Needs_Action" / "INVOICE_APPROVAL_missing.md"
        self.assertTrue(needs_action_file.exists(), "File should be moved to /Needs_Action/")

        # Verify error report created
        error_report = self.test_vault / "Needs_Action" / "ERROR_odoo_invoice_missing_999.md"
        self.assertTrue(error_report.exists(), "Error report should be created")

        error_content = error_report.read_text()
        self.assertIn("Invoice #999", error_content)
        self.assertIn("Missing Client", error_content)

    @patch('phase-3-gold.watchers.approval_listener.execute_full_confirmation_workflow')
    def test_invalid_state(self, mock_confirm):
        """
        Test error handling when invoice is in wrong state (already posted).

        Expected behavior:
        - File moved to /Needs_Action/
        - ERROR_odoo_post_failed_{id}.md created
        - Clear explanation of state mismatch
        """
        # Mock invalid state
        mock_confirm.return_value = {
            'success': False,
            'error_type': 'invalid_state',
            'current_state': 'posted',
            'error': 'Invoice already posted'
        }

        # Create approval file
        approval_file = self.test_vault / "Approved" / "INVOICE_APPROVAL_posted.md"
        approval_content = """---
type: invoice_approval
odoo_invoice_id: 200
task_id: "TEST-POSTED"
client_name: "Already Posted Client"
amount: 750.00
odoo_invoice_url: "http://localhost:8069/web#id=200&model=account.move"
---

# Already Posted Test
"""
        approval_file.write_text(approval_content)

        # Initialize listener
        listener = ApprovalListener(vault_root=str(self.test_vault))

        # Trigger workflow
        listener.orchestrate_approval_workflow(approval_file)

        # Wait for async operations
        time.sleep(1)

        # Verify file moved to /Needs_Action/
        needs_action_file = self.test_vault / "Needs_Action" / "INVOICE_APPROVAL_posted.md"
        self.assertTrue(needs_action_file.exists(), "File should be moved to /Needs_Action/")

        # Verify error report created
        error_report = self.test_vault / "Needs_Action" / "ERROR_odoo_post_failed_200.md"
        self.assertTrue(error_report.exists(), "Error report should be created")

        error_content = error_report.read_text()
        self.assertIn("state 'posted'", error_content)
        self.assertIn("draft", error_content)

    @patch('phase-3-gold.watchers.approval_listener.execute_full_confirmation_workflow')
    def test_odoo_offline(self, mock_confirm):
        """
        Test error handling when Odoo is unreachable.

        Expected behavior:
        - Retry 3 times with exponential backoff
        - After 3 failures: file moved to /Needs_Action/
        - ERROR_max_retries_exceeded_{id}.md created
        - RETRY notifications created
        """
        # Mock connection failure
        mock_confirm.return_value = {
            'success': False,
            'error_type': 'connection_error',
            'error': 'Connection refused'
        }

        # Create approval file
        approval_file = self.test_vault / "Approved" / "INVOICE_APPROVAL_offline.md"
        approval_content = """---
type: invoice_approval
odoo_invoice_id: 300
task_id: "TEST-OFFLINE"
client_name: "Offline Test Client"
amount: 250.00
odoo_invoice_url: "http://localhost:8069/web#id=300&model=account.move"
---

# Odoo Offline Test
"""
        approval_file.write_text(approval_content)

        # Initialize listener
        listener = ApprovalListener(vault_root=str(self.test_vault))

        # Trigger workflow
        listener.orchestrate_approval_workflow(approval_file)

        # Wait for async operations
        time.sleep(1)

        # Verify retry notification created
        retry_files = list((self.test_vault / "Needs_Action").glob("RETRY_odoo_offline_300_*.md"))
        self.assertGreater(len(retry_files), 0, "Retry notification should be created")

        # Note: Full retry logic would be tested in watchdog loop integration test
        # Here we just verify the error handler creates appropriate notifications


class TestApprovalListenerBasic(unittest.TestCase):
    """Basic unit tests for ApprovalListener"""

    def test_file_pattern_validation(self):
        """Test that only INVOICE_APPROVAL_*.md files are processed"""
        listener = ApprovalListener()

        # Valid patterns
        self.assertTrue(listener.file_pattern_regex.match("INVOICE_APPROVAL_test.md"))
        self.assertTrue(listener.file_pattern_regex.match("INVOICE_APPROVAL_12345.md"))

        # Invalid patterns
        self.assertFalse(listener.file_pattern_regex.match("invoice_approval_test.md"))  # lowercase
        self.assertFalse(listener.file_pattern_regex.match("APPROVAL_test.md"))  # missing INVOICE_
        self.assertFalse(listener.file_pattern_regex.match("INVOICE_APPROVAL_test.txt"))  # wrong extension


if __name__ == "__main__":
    # Run tests
    unittest.main(verbosity=2)
