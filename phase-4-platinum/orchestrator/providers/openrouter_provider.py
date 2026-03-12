"""OpenRouter provider for Phase 4 Platinum Brain."""
import os
from openai import OpenAI
from .base_provider import BaseProvider

_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class ProviderError(Exception):
    """Raised when an LLM API call fails."""


class OpenRouterProvider(BaseProvider):
    """Calls OpenRouter via OpenAI-compatible SDK.

    Environment variables:
        OPENROUTER_API_KEY: Required.
        OPENROUTER_MODEL: Model name (default: meta-llama/llama-3-70b).
    """

    DEFAULT_MODEL = "meta-llama/llama-3-70b"

    def __init__(self) -> None:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ProviderError("OPENROUTER_API_KEY is not set")
        self._client = OpenAI(
            base_url=_OPENROUTER_BASE_URL,
            api_key=api_key,
        )
        self._model = os.getenv("OPENROUTER_MODEL", self.DEFAULT_MODEL)

    def complete(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
        """Call OpenRouter chat completions and return response text."""
        try:
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as exc:
            raise ProviderError(f"OpenRouter API error: {exc}") from exc
