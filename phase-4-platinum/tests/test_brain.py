"""Unit tests for Brain — provider dispatch and error handling."""
import warnings
import pytest
from unittest.mock import MagicMock, patch


def test_anthropic_provider_selected(monkeypatch):
    """LLM_PROVIDER=anthropic → AnthropicProvider instantiated."""
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    with patch("orchestrator.providers.anthropic_provider.anthropic.Anthropic"):
        from orchestrator.brain import Brain
        brain = Brain()
        assert brain._provider_name == "anthropic"


def test_groq_provider_selected(monkeypatch):
    """LLM_PROVIDER=groq → GroqProvider instantiated."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    with patch("orchestrator.providers.groq_provider.Groq"):
        from importlib import reload
        import orchestrator.brain as brain_mod
        reload(brain_mod)
        brain = brain_mod.Brain(provider="groq")
        assert brain._provider_name == "groq"


def test_openrouter_provider_selected(monkeypatch):
    """LLM_PROVIDER=openrouter → OpenRouterProvider instantiated."""
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    with patch("orchestrator.providers.openrouter_provider.OpenAI"):
        from importlib import reload
        import orchestrator.brain as brain_mod
        reload(brain_mod)
        brain = brain_mod.Brain(provider="openrouter")
        assert brain._provider_name == "openrouter"


def test_invalid_provider_raises_configuration_error(monkeypatch):
    """LLM_PROVIDER=bad → ConfigurationError raised."""
    from orchestrator.brain import Brain, ConfigurationError
    with pytest.raises(ConfigurationError, match="bad"):
        Brain(provider="bad")


def test_missing_provider_defaults_to_anthropic_with_warning(monkeypatch):
    """Missing LLM_PROVIDER → defaults to anthropic, emits warning."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    with patch("orchestrator.providers.anthropic_provider.anthropic.Anthropic"):
        from importlib import reload
        import orchestrator.brain as brain_mod
        reload(brain_mod)
        # Delete AFTER reload so load_dotenv() re-read is undone
        monkeypatch.delenv("LLM_PROVIDER", raising=False)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            brain = brain_mod.Brain()
            assert any("anthropic" in str(w.message).lower() for w in caught)
        assert brain._provider_name == "anthropic"
