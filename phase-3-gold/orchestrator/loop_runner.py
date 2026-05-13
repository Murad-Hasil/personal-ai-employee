"""Main Ralph Wiggum loop runner with file-movement completion strategy."""
import os
import time
import logging
import random
from datetime import datetime
from .vault import Vault
from .audit_logger import AuditLogger
from .task_state_machine import TaskStateMachine, TaskState, wait_for_approval

logger = logging.getLogger(__name__)


def run_enhanced_loop(vault: Vault) -> None:
    """
    Run enhanced orchestrator loop with file-movement completion strategy.

    The loop continues processing a single task through all steps until
    the file successfully moves to /Done (or fails after max retries).

    Args:
        vault: Vault instance
    """
    logger.info("=== Enhanced Loop Starting (File-Movement Strategy) ===")

    # Initialize audit logger
    audit = AuditLogger(vault.vault_path)

    # Get approval timeout from env
    timeout_hours = int(os.getenv("APPROVAL_TIMEOUT_HOURS", "24"))

    while True:
        # WATCH: List tasks in /Needs_Action
        needs_action_tasks = vault.list_files("Needs_Action", "*.md")

        if not needs_action_tasks:
            logger.info("No tasks in /Needs_Action, loop complete")
            break

        # Pick oldest task (by creation time)
        tasks_with_mtime = [(t, t.stat().st_mtime) for t in needs_action_tasks]
        tasks_with_mtime.sort(key=lambda x: x[1])
        task_file = tasks_with_mtime[0][0]

        logger.info(f"Processing task: {task_file.name}")

        # Create state machine for this task
        task_sm = TaskStateMachine(task_file, vault)

        # Loop until task reaches terminal state
        while not task_sm.is_terminal():

            if task_sm.state == TaskState.PENDING:
                # READ step
                task_content = vault.read_file(f"Needs_Action/{task_file.name}")
                logger.info(f"READ: Loaded task content ({len(task_content)} chars)")
                task_sm.transition(TaskState.PLANNING)

            elif task_sm.state == TaskState.PLANNING:
                # PLAN step (placeholder - would call planner)
                logger.info("PLAN: Generating task plan...")
                # Simulate planning
                time.sleep(0.5)
                task_sm.transition(TaskState.PLANNED)

            elif task_sm.state == TaskState.PLANNED:
                # DECIDE step (placeholder - would call brain)
                logger.info("DECIDE: Calling brain for decision...")
                # Simulate brain decision
                time.sleep(0.5)

                # Check if sensitive action (requires approval)
                is_sensitive = "email" in task_file.name.lower()

                if is_sensitive:
                    task_sm.transition(TaskState.AWAITING_APPROVAL)
                    task_sm.approval_start_time = datetime.now()
                else:
                    task_sm.transition(TaskState.APPROVED)

            elif task_sm.state == TaskState.AWAITING_APPROVAL:
                # GATE step
                approval_result = wait_for_approval(
                    task_file.stem,
                    vault,
                    timeout_hours
                )

                if approval_result == "APPROVED":
                    task_sm.transition(TaskState.APPROVED)
                elif approval_result == "REJECTED":
                    # Move to /Rejected
                    rejected_path = vault.vault_path / "Rejected" / task_file.name
                    task_file.rename(rejected_path)

                    # Audit log rejection
                    audit.log(
                        action="reject_task",
                        target=str(task_file.name),
                        outcome="success",
                        metadata={"moved_to": "Rejected", "reason": "user_rejected"}
                    )

                    logger.info(f"Moved to /Rejected: {task_file.name}")
                    task_sm.transition(TaskState.FAILED)
                else:  # TIMEOUT
                    # Move to /Rejected with timeout note
                    rejected_path = vault.vault_path / "Rejected" / task_file.name
                    task_file.rename(rejected_path)

                    # Add timeout note
                    metadata, content = vault.read_with_frontmatter(f"Rejected/{task_file.name}")
                    metadata['timeout_reason'] = f"Approval timeout after {timeout_hours}h"
                    vault.write_with_frontmatter(f"Rejected/{task_file.name}", metadata, content)

                    # Audit log timeout
                    audit.log(
                        action="reject_task",
                        target=str(task_file.name),
                        outcome="success",
                        metadata={"moved_to": "Rejected", "reason": "approval_timeout", "timeout_hours": timeout_hours}
                    )

                    logger.info(f"Moved to /Rejected (timeout): {task_file.name}")
                    task_sm.transition(TaskState.FAILED)

            elif task_sm.state in [TaskState.APPROVED, TaskState.RETRYING]:
                # ACT step (placeholder - would execute action)
                logger.info("ACT: Executing action...")

                # Simulate action (with potential failure)
                action_success = random.random() > 0.1  # 90% success rate

                if action_success:
                    logger.info("✓ Action completed successfully")

                    # WRITE step: Move task to /Done
                    done_path = vault.vault_path / "Done" / task_file.name
                    done_path.parent.mkdir(parents=True, exist_ok=True)
                    task_file.rename(done_path)

                    # Audit log task completion
                    audit.log(
                        action="complete_task",
                        target=str(task_file.name),
                        outcome="success",
                        metadata={
                            "moved_to": "Done",
                            "retry_count": task_sm.retry_count,
                            "processing_time_seconds": (datetime.now() - task_sm.approval_start_time).total_seconds() if task_sm.approval_start_time else None
                        }
                    )

                    logger.info(f"LOOP COMPLETE: {task_file.name} → Done")
                    task_sm.transition(TaskState.COMPLETED)
                else:
                    # Action failed
                    result = task_sm.handle_action_failure("Simulated failure")

                    if result == "GIVE_UP":
                        # Audit log failure
                        audit.log(
                            action="fail_task",
                            target=str(task_file.name),
                            outcome="failed",
                            error="Max retries exhausted",
                            metadata={"retry_count": task_sm.retry_count, "left_in": "Needs_Action"}
                        )

                        # Leave in /Needs_Action, pick next task
                        logger.error(f"Task failed, left in /Needs_Action: {task_file.name}")
                        break

            else:
                logger.error(f"Unexpected state: {task_sm.state}")
                task_sm.transition(TaskState.FAILED)

        # Task complete (or failed), pick next task
        logger.info(f"Task {task_file.name} finished with state: {task_sm.state.value}")

    logger.info("=== Enhanced Loop Complete ===")
