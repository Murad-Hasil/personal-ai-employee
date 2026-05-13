"""HITL gate — Phase 1 stub.

Phase 2+ will check mcp-tool-registry for sensitive action classification.
"""


def is_sensitive(decision: dict) -> bool:
    """Phase 1: always False. Returns decision['sensitive'] field if present."""
    return decision.get("sensitive", False)
