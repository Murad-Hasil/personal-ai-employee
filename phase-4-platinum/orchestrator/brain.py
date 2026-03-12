"""Provider-agnostic Brain for Phase 4 Platinum.

Usage:
    from orchestrator.brain import Brain
    brain = Brain()          # reads LLM_PROVIDER from env
    response = brain.ask("What is the status of invoice #42?")

Environment variables:
    LLM_PROVIDER: 'anthropic' | 'groq' | 'openrouter' (default: anthropic)
"""
import logging
import os
import warnings
from dotenv import load_dotenv

from .providers.base_provider import BaseProvider

load_dotenv()
logger = logging.getLogger(__name__)

_VALID_PROVIDERS = {"anthropic", "groq", "openrouter"}


class ConfigurationError(Exception):
    """Raised when Brain cannot be initialised due to bad configuration."""


class ProviderError(Exception):
    """Raised when the LLM provider returns an error."""


def _build_provider(provider_name: str) -> BaseProvider:
    """Instantiate the correct provider class."""
    if provider_name == "anthropic":
        from .providers.anthropic_provider import AnthropicProvider
        return AnthropicProvider()
    if provider_name == "groq":
        from .providers.groq_provider import GroqProvider
        return GroqProvider()
    if provider_name == "openrouter":
        from .providers.openrouter_provider import OpenRouterProvider
        return OpenRouterProvider()
    raise ConfigurationError(
        f"Unknown LLM_PROVIDER '{provider_name}'. "
        f"Valid values: {sorted(_VALID_PROVIDERS)}"
    )


class Brain:
    """Provider-agnostic LLM interface.

    Reads LLM_PROVIDER from the environment to select a backend.
    """

    def __init__(self, provider: str | None = None) -> None:
        """Initialise Brain with the specified or env-configured provider.

        Args:
            provider: Override LLM_PROVIDER env var (useful in tests).

        Raises:
            ConfigurationError: If provider is unsupported.
        """
        provider_name = provider or os.getenv("LLM_PROVIDER")
        if provider_name is None:
            warnings.warn(
                "LLM_PROVIDER not set — defaulting to 'anthropic'",
                stacklevel=2,
            )
            provider_name = "anthropic"
        provider_name = provider_name.lower().strip()
        if provider_name not in _VALID_PROVIDERS:
            raise ConfigurationError(
                f"Unsupported LLM_PROVIDER '{provider_name}'. "
                f"Valid values: {sorted(_VALID_PROVIDERS)}"
            )
        self._provider: BaseProvider = _build_provider(provider_name)
        self._provider_name = provider_name
        logger.info("Brain initialised with provider: %s", provider_name)

    def ask(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
        """Send a prompt to the LLM and return the response.

        Args:
            prompt: The user/task message.
            system: Optional system instruction.
            max_tokens: Maximum tokens in the response.

        Returns:
            Response text string.

        Raises:
            ProviderError: If the API call fails.
        """
        logger.debug("Brain.ask [%s] prompt length=%d", self._provider_name, len(prompt))
        try:
            return self._provider.complete(prompt, system=system, max_tokens=max_tokens)
        except Exception as exc:
            raise ProviderError(f"[{self._provider_name}] {exc}") from exc
