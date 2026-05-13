"""Task state machine for Ralph Wiggum loop."""
import time
import logging
from enum import Enum
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from .vault import Vault

logger = logging.getLogger(__name__)


class TaskState(Enum):
    """Task processing states."""
    PENDING = "pending"
    PLANNING = "planning"
    PLANNED = "planned"
    DECIDING = "deciding"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    ACTING = "acting"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskStateMachine:
    """
    State machine for task processing with file-movement completion.

    Ensures tasks progress through all steps until file moves to /Done.
    """

    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAYS = [10, 20, 40]  # seconds (exponential backoff)

    def __init__(self, task_file: Path, vault: Vault):
        """
        Initialize task state machine.

        Args:
            task_file: Path to task file in /Needs_Action
            vault: Vault instance
        """
        self.task_file = task_file
        self.vault = vault
        self.state = TaskState.PENDING
        self.retry_count = 0
        self.approval_start_time: Optional[datetime] = None

    def transition(self, new_state: TaskState) -> None:
        """
        Transition to new state with logging.

        Args:
            new_state: Target state
        """
        logger.info(f"Task {self.task_file.name}: {self.state.value} → {new_state.value}")
        self.state = new_state

    def is_terminal(self) -> bool:
        """Check if task is in a terminal state."""
        return self.state in [TaskState.COMPLETED, TaskState.FAILED]

    def handle_action_failure(self, error: str) -> str:
        """
        Handle action failure with retry logic.

        Args:
            error: Error message

        Returns:
            "RETRY" | "GIVE_UP"
        """
        if self.retry_count < self.MAX_RETRIES:
            delay = self.RETRY_DELAYS[self.retry_count]
            logger.warning(
                f"Action failed ({error}), retrying in {delay}s "
                f"(attempt {self.retry_count + 1}/{self.MAX_RETRIES})"
            )
            time.sleep(delay)
            self.retry_count += 1
            self.transition(TaskState.RETRYING)
            return "RETRY"
        else:
            logger.error(f"Max retries exhausted for {self.task_file.name}, marking failed")
            self.transition(TaskState.FAILED)
            return "GIVE_UP"


def wait_for_approval(
    task_name: str,
    vault: Vault,
    timeout_hours: int = 24
) -> str:
    """
    Poll approval-signals.log every 30 seconds until APPROVED or timeout.

    Args:
        task_name: Task name (stem of file without .md extension)
        vault: Vault instance
        timeout_hours: Max hours to wait (default: 24)

    Returns:
        "APPROVED" | "REJECTED" | "TIMEOUT"
    """
    approval_file = vault.vault_path / "Logs" / "approval-signals.log"
    poll_interval = 30  # seconds
    start_time = datetime.now()
    timeout_delta = timedelta(hours=timeout_hours)

    logger.info(f"Waiting for approval: {task_name} (timeout: {timeout_hours}h)")

    while True:
        # Check timeout
        elapsed = datetime.now() - start_time
        if elapsed > timeout_delta:
            logger.warning(f"Approval timeout for {task_name}")
            return "TIMEOUT"

        # Check for approval signals
        signals = read_approval_signals(approval_file)

        for signal in signals:
            if task_name in signal:
                if "APPROVED" in signal.upper():
                    logger.info(f"✓ Approval received: {task_name}")
                    return "APPROVED"
                elif "REJECTED" in signal.upper():
                    logger.info(f"✗ Rejection received: {task_name}")
                    return "REJECTED"

        # Sleep before next poll
        time.sleep(poll_interval)


def read_approval_signals(signal_file: Path) -> list:
    """
    Read approval signals from log file.

    Args:
        signal_file: Path to approval-signals.log

    Returns:
        List of signal lines
    """
    if not signal_file.exists():
        return []

    try:
        with open(signal_file, 'r') as f:
            signals_content = f.read()
        return [line.strip() for line in signals_content.split('\n') if line.strip()]

    except Exception as e:
        logger.warning(f"Failed to read approval signals: {e}")
        return []
