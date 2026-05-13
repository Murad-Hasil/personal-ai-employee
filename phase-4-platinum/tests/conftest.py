"""Test fixtures for Phase 4 Platinum."""
import os
import pytest
from pathlib import Path


@pytest.fixture
def vault_dir(tmp_path):
    """Create a temporary vault scaffold."""
    folders = [
        "Needs_Action", "In_Progress/cloud", "In_Progress/local",
        "Pending_Approval", "Approved", "Done", "Logs", "Plans",
    ]
    for folder in folders:
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
    return tmp_path


@pytest.fixture
def mock_brain():
    """A Brain stub that returns a predictable response."""
    class _MockBrain:
        def ask(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
            return f"mock response for: {prompt[:50]}"
    return _MockBrain()


@pytest.fixture(autouse=False)
def clean_env(monkeypatch):
    """Remove LLM env vars so tests can set their own."""
    for key in ["LLM_PROVIDER", "ANTHROPIC_API_KEY", "GROQ_API_KEY",
                "OPENROUTER_API_KEY", "AGENT_ID", "AGENT_DOMAIN"]:
        monkeypatch.delenv(key, raising=False)
