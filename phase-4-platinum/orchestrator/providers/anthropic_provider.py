"""Anthropic Claude provider for Phase 4 Platinum Brain."""
import os
import anthropic
from .base_provider import BaseProvider


class ProviderError(Exception):
    """Raised when an LLM API call fails."""


class AnthropicProvider(BaseProvider):
    """Calls Anthropic Messages API.

    Environment variables:
        ANTHROPIC_API_KEY: Required.
        ANTHROPIC_MODEL: Model name (default: claude-sonnet-4-6).
    """

    DEFAULT_MODEL = "claude-sonnet-4-6"

    def __init__(self) -> None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = os.getenv("ANTHROPIC_MODEL", self.DEFAULT_MODEL)

    def complete(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
        """Call Anthropic Messages API and return response text."""
        try:
            kwargs: dict = {
                "model": self._model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system:
                kwargs["system"] = system
            response = self._client.messages.create(**kwargs)
            return response.content[0].text
        except Exception as exc:
            raise ProviderError(f"Anthropic API error: {exc}") from exc
