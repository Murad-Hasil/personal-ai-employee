"""
Enhanced Ralph Wiggum loop - compatibility wrapper.

This module has been refactored to comply with the 200-line constitution limit.
The functionality is now split across:
- task_state_machine.py: TaskStateMachine and approval logic
- loop_runner.py: Main loop implementation

This file maintains backwards compatibility by re-exporting all functions.
"""

from .task_state_machine import TaskState, TaskStateMachine, wait_for_approval
from .loop_runner import run_enhanced_loop

__all__ = [
    'TaskState',
    'TaskStateMachine',
    'wait_for_approval',
    'run_enhanced_loop'
]
