"""brain.py — Action decision Brain (Phase 2).

Calls Claude with tool-use support for send_email.
Returns a decision dict from either a tool_use block or JSON text response.
"""
import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from orchestrator.gmail_tool import SEND_EMAIL_TOOL

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")


def load_system_prompt() -> str:
    return (Path(__file__).parent / "prompts" / "system.md").read_text(encoding="utf-8")


def reason(task_content: str, plan: dict | None = None) -> dict:
    """Call Claude to decide action for a task. Returns decision dict."""
    client = anthropic.Anthropic()
    context = task_content
    if plan:
        context += f"\n\nPLAN SUMMARY:\n{plan.get('task_summary', '')}\nRequires HITL: {plan.get('requires_hitl', False)}"

    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=1024,
        system=load_system_prompt(),
        tools=[SEND_EMAIL_TOOL],
        messages=[{"role": "user", "content": context}],
    )

    # Check for tool_use response (Claude wants to call send_email)
    for block in response.content:
        if block.type == "tool_use" and block.name == "send_email":
            return {
                "action": "send_email",
                "sensitive": True,
                "tool": "send_email",
                "tool_params": dict(block.input),
                "outcome_note": "Claude drafted an email reply for HITL approval",
                "confidence": "high",
            }

    # Fall back to JSON text response
    for block in response.content:
        if hasattr(block, "text"):
            return json.loads(block.text.strip())

    raise ValueError("No parseable response from Claude brain")
