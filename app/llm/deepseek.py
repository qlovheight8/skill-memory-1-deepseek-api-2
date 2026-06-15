import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.llm.gateway import LLMConfigurationError, LLMProviderError
from app.llm.schemas import ChatMessage, ChatResult


class _Usage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class _ResponseMessage(BaseModel):
    content: str


class _Choice(BaseModel):
    message: _ResponseMessage


class _DeepSeekResponse(BaseModel):
    model: str
    choices: list[_Choice]
    usage: _Usage | None = None


class DeepSeekGateway:
    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        if not self._settings.deepseek_api_key:
            raise LLMConfigurationError("DEEPSEEK_API_KEY is not configured")

        payload = {
            "model": self._settings.deepseek_model,
            "messages": [message.model_dump() for message in messages],
        }
        headers = {"Authorization": f"Bearer {self._settings.deepseek_api_key}"}

        try:
            async with httpx.AsyncClient(
                base_url=self._settings.deepseek_base_url,
                timeout=self._settings.deepseek_timeout_seconds,
                transport=self._transport,
            ) as client:
                response = await client.post("/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                result = _DeepSeekResponse.model_validate(response.json())
        except (httpx.HTTPError, ValidationError, ValueError) as exc:
            raise LLMProviderError("DeepSeek request failed") from exc

        if not result.choices:
            raise LLMProviderError("DeepSeek returned no choices")

        usage = result.usage or _Usage()
        return ChatResult(
            content=result.choices[0].message.content,
            model=result.model,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
        )
