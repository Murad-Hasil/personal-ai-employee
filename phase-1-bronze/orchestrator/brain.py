"""brain.py — Claude API wrapper; returns BrainDecision dict (Phase 1)."""
import json
import os
from pathlib import Path

import anthropic


def load_system_prompt() -> str:
    """Load the Brain system prompt from prompts/system.md."""
    prompt_path = Path(__file__).parent / "prompts" / "system.md"
    if not prompt_path.exists():
        raise FileNotFoundError(
            f"Brain system prompt not found at {prompt_path}\n"
            "Ensure orchestrator/prompts/system.md exists."
        )
    return prompt_path.read_text(encoding="utf-8")


def reason(task_content: str) -> dict:
    """Call Claude; return parsed BrainDecision dict. Raises on failure.

    Raises:
        json.JSONDecodeError: if Claude returns non-JSON text.
        anthropic.APIError: on API failure (timeout, auth, etc.).
    """
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=1024,
        system=load_system_prompt(),
        messages=[{"role": "user", "content": task_content}],
    )
    raw = response.content[0].text.strip()
    decision: dict = json.loads(raw)
    return decision
