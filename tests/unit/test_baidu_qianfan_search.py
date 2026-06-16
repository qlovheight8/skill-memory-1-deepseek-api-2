import json

import httpx

from app.config import Settings
from app.services.search_service import get_search_provider
from app.tools.web_search import BaiduQianfanSearchProvider, DisabledSearchProvider


def test_baidu_provider_sends_qianfan_search_request_and_parses_results() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers["authorization"]
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "result": {
                    "references": [
                        {
                            "title": "Tong Hua Zhen",
                            "snippet": "A public search snippet",
                            "url": "https://example.com/tonghua",
                        }
                    ]
                }
            },
        )

    provider = BaiduQianfanSearchProvider(
        bearer_token="Bearer token-value",
        endpoint="https://qianfan.baidubce.com/v2/ai_search/web_search",
        search_source="baidu_search_v2",
        resource_type_filter="web",
        timeout_seconds=10,
        transport=httpx.MockTransport(handler),
    )

    results = provider.search("Tong Hua Zhen", max_results=3)

    assert captured["url"] == "https://qianfan.baidubce.com/v2/ai_search/web_search"
    assert captured["authorization"] == "Bearer token-value"
    assert captured["body"] == {
        "messages": [{"role": "user", "content": "Tong Hua Zhen"}],
        "search_source": "baidu_search_v2",
        "resource_type_filter": "web",
    }
    assert results[0].title == "Tong Hua Zhen"
    assert results[0].url == "https://example.com/tonghua"


def test_baidu_provider_supports_comma_separated_resource_filter() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["resource_type_filter"] == ["web", "image"]
        return httpx.Response(200, json={"data": []})

    provider = BaiduQianfanSearchProvider(
        bearer_token="token-value",
        endpoint="https://qianfan.baidubce.com/v2/ai_search/web_search",
        search_source="baidu_search_v2",
        resource_type_filter="web,image",
        timeout_seconds=10,
        transport=httpx.MockTransport(handler),
    )

    assert provider.search("query", max_results=3) == []


def test_search_provider_factory_requires_baidu_token() -> None:
    provider = get_search_provider(
        Settings(web_search_provider="baidu_qianfan", baidu_qianfan_bearer_token=None)
    )

    assert isinstance(provider, DisabledSearchProvider)


def test_search_provider_factory_creates_baidu_provider() -> None:
    provider = get_search_provider(
        Settings(web_search_provider="baidu_qianfan", baidu_qianfan_bearer_token="token-value")
    )

    assert isinstance(provider, BaiduQianfanSearchProvider)
