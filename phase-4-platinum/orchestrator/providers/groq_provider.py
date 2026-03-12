"""Groq Llama provider for Phase 4 Platinum Brain."""
import os
from groq import Groq
from .base_provider import BaseProvider


class ProviderError(Exception):
    """Raised when an LLM API call fails."""


class GroqProvider(BaseProvider):
    """Calls Groq chat completions API.

    Environment variables:
        GROQ_API_KEY: Required.
        GROQ_MODEL: Model name (default: llama3-8b-8192).
    """

    DEFAULT_MODEL = "llama3-8b-8192"

    def __init__(self) -> None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ProviderError("GROQ_API_KEY is not set")
        self._client = Groq(api_key=api_key)
        self._model = os.getenv("GROQ_MODEL", self.DEFAULT_MODEL)

    def complete(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
        """Call Groq chat completions and return response text."""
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
            raise ProviderError(f"Groq API error: {exc}") from exc
