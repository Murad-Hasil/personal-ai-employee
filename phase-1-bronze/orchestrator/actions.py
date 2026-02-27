"""actions.py — action dispatcher (Phase 1: move_to_done only)."""
from pathlib import Path


def execute(decision: dict, task_path: Path, vault) -> str:
    """Dispatch the action from a BrainDecision.

    Phase 1 supports only action: "move_to_done".
    Unsupported actions are logged as WARN and return "unsupported".
    """
    action = decision.get("action")
    if action == "move_to_done":
        vault.complete_task(task_path, decision)
        return "moved_to_done"
    else:
        vault.log(
            "orchestrator",
            "act",
            str(task_path.name),
            f"unsupported action: {action}",
            "WARN",
        )
        return "unsupported"
