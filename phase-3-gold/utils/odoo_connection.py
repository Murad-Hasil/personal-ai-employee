"""
Odoo Connection Utilities

Provides connection pooling, timeout handling, and retry logic for XML-RPC calls.

Author: AI Employee (Phase 3 Gold)
Created: 2026-02-22
"""

import time
import logging
import xmlrpc.client
import http.client
from typing import Any, Callable

logger = logging.getLogger(__name__)


class TimeoutTransport(xmlrpc.client.Transport):
    """
    Custom XML-RPC transport with configurable timeout.

    Prevents indefinite hangs on network issues or slow Odoo responses.
    """

    def __init__(self, timeout: int = 120, *args, **kwargs):
        """
        Initialize transport with timeout.

        Args:
            timeout: Socket timeout in seconds (default: 120)
        """
        self.timeout = timeout
        super().__init__(*args, **kwargs)

    def make_connection(self, host):
        """Create HTTP connection with timeout."""
        conn = http.client.HTTPConnection(host, timeout=self.timeout)
        return conn


def execute_with_retry(
    func: Callable,
    max_retries: int = 3,
    backoff_factor: float = 2.0,
    retry_on_codes: list = None
) -> Any:
    """
    Execute function with exponential backoff retry logic.

    Only retries on transient errors (5xx codes). Permanent errors
    (4xx, authentication) fail immediately.

    Args:
        func: Function to execute (should raise xmlrpc.client.Fault on error)
        max_retries: Maximum number of retry attempts (default: 3)
        backoff_factor: Exponential backoff multiplier (default: 2.0)
        retry_on_codes: List of fault codes to retry (default: [500, 502, 503, 504])

    Returns:
        Function execution result

    Raises:
        Exception: Re-raises last exception if all retries exhausted
    """
    # TODO: T019 - Implement retry logic with exponential backoff
    if retry_on_codes is None:
        retry_on_codes = [500, 502, 503, 504]

    for attempt in range(max_retries):
        try:
            return func()
        except xmlrpc.client.Fault as e:
            fault_code = e.faultCode
            logger.error(
                f"Odoo API error [attempt {attempt + 1}/{max_retries}]: "
                f"[{fault_code}] {e.faultString}"
            )

            # Don't retry permanent errors (4xx, authentication)
            if fault_code not in retry_on_codes:
                raise

            # Retry transient errors with exponential backoff
            if attempt < max_retries - 1:
                sleep_time = backoff_factor ** attempt
                logger.info(f"Retrying in {sleep_time}s...")
                time.sleep(sleep_time)
                continue

            # Max retries exhausted
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

    # Should not reach here
    raise Exception("Retry logic error")
