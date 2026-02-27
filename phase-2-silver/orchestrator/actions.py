"""actions.py — Action dispatcher (Phase 2).

execute() routes decision dicts to the appropriate implementation:
- move_to_done: vault.complete_task()
- send_email: gmail_tool.send_email_reply() (only called after HITL approval)
"""
import os
from datetime import datetime, timezone
from pathlib import Path

from orchestrator import gmail_tool


def execute(decision: dict, task: Path, vault) -> str:
    """Execute a decision. Returns a result string."""
    action = decision.get("action")

    if action == "move_to_done":
        vault.complete_task(task, decision)
        return "moved_to_done"

    if action == "send_email":
        creds_path = os.environ.get("GOOGLE_CREDENTIALS_PATH", "")
        token_path = os.environ.get("GOOGLE_TOKEN_PATH", "")
        service = gmail_tool.get_gmail_service(creds_path, token_path)
        params = decision.get("tool_params") or {}
        result = gmail_tool.send_email_reply(
            service,
            to=params.get("to", ""),
            subject=params.get("subject", ""),
            body=params.get("body", ""),
            thread_id=params.get("thread_id"),
        )
        if result["status"] == "success":
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            with open(task, "a", encoding="utf-8") as fh:
                fh.write(
                    f"\n\n## Send Confirmation\n\n"
                    f"**Sent at**: {ts}\n"
                    f"**Status**: success\n"
                    f"**Gmail message_id**: {result.get('message_id', '')}\n"
                )
            vault.complete_task(task, {**decision, "outcome_note": f"Email sent to {params.get('to')}"})
            return "email_sent"
        else:
            vault.log("orchestrator", "act", task.name,
                      f"email send failed: {result.get('error')}", "ERROR")
            return "email_failed"

    vault.log("orchestrator", "act", task.name, f"unsupported action: {action}", "WARN")
    return "unsupported"
