from typing import Protocol

from app.llm.schemas import ChatMessage, ChatResult


class LLMConfigurationError(RuntimeError):
    pass


class LLMProviderError(RuntimeError):
    pass


class LLMGateway(Protocol):
    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        """Generate a chat response."""
        ...

