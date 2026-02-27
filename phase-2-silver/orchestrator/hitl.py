"""hitl.py — Human-in-the-Loop safety gate (Phase 2).

is_sensitive(): classifies whether a plan requires approval.
write_approval_request(): writes APPROVAL_*.md to /Needs_Action/.
"""
import os
from datetime import datetime, timezone
from pathlib import Path


def is_sensitive(plan: dict) -> bool:
    """Return True if the plan requires human approval before execution."""
    return bool(plan.get("requires_hitl", False)) or plan.get("confidence") == "low"


def write_approval_request(
    plan: dict,
    task: Path,
    proposed_action: dict,
    vault,
) -> Path:
    """Write an ApprovalRequest file to /Needs_Action/.

    Returns the path to the created (or existing) approval file.
    Does NOT create a duplicate if one already exists for this task.
    """
    existing = vault.approval_request_exists(task.stem)
    if existing:
        vault.log("orchestrator", "gate", task.name,
                  f"approval request already exists: {existing.name}", "WARN")
        return existing

    action_type = proposed_action.get("action", "send_email")
    filename = f"APPROVAL_{action_type}_{task.name}"
    dest = vault.path / "Needs_Action" / filename

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    to = proposed_action.get("tool_params", {}).get("to", "unknown") if proposed_action.get("tool_params") else "unknown"
    subject = proposed_action.get("tool_params", {}).get("subject", "") if proposed_action.get("tool_params") else ""
    body = proposed_action.get("tool_params", {}).get("body", "") if proposed_action.get("tool_params") else ""
    thread_id = proposed_action.get("tool_params", {}).get("thread_id", "") if proposed_action.get("tool_params") else ""

    content = (
        f"---\nsource_task: {task.name}\naction_type: {action_type}\n"
        f"created_at: {ts}\nstatus: pending_approval\nsensitive: true\n"
        f"to: {to}\nsubject: {subject}\nthread_id: {thread_id or 'null'}\n---\n\n"
        f"## Proposed Action: Send Email\n\n"
        f"**To**: {to}\n**Subject**: {subject}\n\n**Body**:\n\n{body}\n\n"
        f"---\n*Move this file to `/Approved/` to execute. Move to `/Rejected/` to cancel.*\n"
    )
    os.makedirs(dest.parent, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    vault.log("orchestrator", "gate", filename,
              f"approval request written for action={action_type}, to={to}")
    return dest
