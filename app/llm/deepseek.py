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
        except httpx.HTTPStatusError as exc:
            raise LLMProviderError(self._humanize_http_error(exc.response.status_code)) from exc
        except httpx.TimeoutException as exc:
            raise LLMProviderError("DeepSeek 请求超时，请稍后重试或调大超时时间。") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError(
                "DeepSeek 网络请求失败，请检查网络、Base URL 或服务状态。"
            ) from exc
        except (ValidationError, ValueError) as exc:
            raise LLMProviderError("DeepSeek 返回格式异常，无法解析为有效结果。") from exc

        if not result.choices:
            raise LLMProviderError("DeepSeek returned no choices")

        usage = result.usage or _Usage()
        return ChatResult(
            content=result.choices[0].message.content,
            model=result.model,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
        )

    def _humanize_http_error(self, status_code: int) -> str:
        if status_code in {401, 403}:
            return "DeepSeek API Key 无效、权限不足或已失效。"
        if status_code in {402, 429}:
            return "DeepSeek 额度不足、余额不足或触发限流。"
        if 500 <= status_code:
            return "DeepSeek 服务暂时不可用，请稍后重试。"
        return f"DeepSeek 请求失败，HTTP 状态码：{status_code}。"
