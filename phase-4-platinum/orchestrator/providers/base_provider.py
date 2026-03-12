"""Abstract base class for all LLM providers."""
from abc import ABC, abstractmethod


class BaseProvider(ABC):
    """Provider-agnostic LLM interface.

    All concrete providers MUST implement `complete()`.
    """

    @abstractmethod
    def complete(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
        """Send a prompt and return the response text.

        Args:
            prompt: User/task message.
            system: System instruction (empty string → provider default).
            max_tokens: Maximum response tokens.

        Returns:
            Response text from the LLM.

        Raises:
            ProviderError: If the API call fails.
        """
