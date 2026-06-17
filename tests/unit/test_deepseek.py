import asyncio
import json

import httpx

from app.config import Settings
from app.llm.deepseek import DeepSeekGateway
from app.llm.gateway import LLMConfigurationError, LLMProviderError
from app.llm.schemas import ChatMessage


def test_gateway_requires_api_key() -> None:
    gateway = DeepSeekGateway(Settings(deepseek_api_key=None))

    async def run() -> None:
        try:
            await gateway.chat([ChatMessage(role="user", content="hello")])
        except LLMConfigurationError:
            return
        raise AssertionError("Expected LLMConfigurationError")

    asyncio.run(run())


def test_gateway_parses_mocked_response_without_real_api_call() -> None:
    async def run() -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            assert request.headers["authorization"] == "Bearer test-key"
            body = json.loads(request.content)
            assert body["model"] == "deepseek-chat"
            return httpx.Response(
                200,
                json={
                    "model": "deepseek-chat",
                    "choices": [{"message": {"content": "mocked result"}}],
                    "usage": {"prompt_tokens": 2, "completion_tokens": 3},
                },
            )

        gateway = DeepSeekGateway(
            Settings(deepseek_api_key="test-key"),
            transport=httpx.MockTransport(handler),
        )
        result = await gateway.chat([ChatMessage(role="user", content="hello")])

        assert result.content == "mocked result"
        assert result.prompt_tokens == 2
        assert result.completion_tokens == 3

    asyncio.run(run())


def test_gateway_humanizes_quota_or_rate_limit_errors() -> None:
    async def run() -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(429, json={"error": "insufficient quota"}, request=request)

        gateway = DeepSeekGateway(
            Settings(deepseek_api_key="test-key"),
            transport=httpx.MockTransport(handler),
        )
        try:
            await gateway.chat([ChatMessage(role="user", content="hello")])
        except LLMProviderError as exc:
            assert "额度不足" in str(exc)
            return
        raise AssertionError("Expected LLMProviderError")

    asyncio.run(run())
