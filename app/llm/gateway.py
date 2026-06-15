from typing import Protocol

from app.llm.schemas import ChatMessage, ChatResult


class LLMProviderError(RuntimeError):
    pass


class LLMConfigurationError(LLMProviderError):
    pass


class LLMGateway(Protocol):
    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        """Generate a chat response."""
        ...
