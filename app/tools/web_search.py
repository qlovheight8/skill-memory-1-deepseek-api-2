from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass(frozen=True)
class WebSearchItem:
    title: str
    snippet: str
    url: str
    confidence: float


class WebSearchProvider(Protocol):
    @property
    def name(self) -> str:
        """Provider name saved with search results."""
        ...

    def search(self, query: str, max_results: int) -> list[WebSearchItem]:
        """Search the web or configured provider."""
        ...


class DisabledSearchProvider:
    name = "disabled"

    def search(self, query: str, max_results: int) -> list[WebSearchItem]:
        return []


class FixtureSearchProvider:
    name = "fixture"

    def search(self, query: str, max_results: int) -> list[WebSearchItem]:
        return [
            WebSearchItem(
                title=f"{query} 资料补充",
                snippet=f"{query} 的联网补充资料，需人工核实后再作为确定事实使用。",
                url=f"https://example.com/search?q={query}",
                confidence=0.35,
            )
        ][:max_results]


class BaiduQianfanSearchProvider:
    name = "baidu_qianfan"

    def __init__(
        self,
        *,
        bearer_token: str,
        endpoint: str,
        search_source: str,
        resource_type_filter: str,
        timeout_seconds: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._bearer_token = bearer_token.removeprefix("Bearer ").strip()
        self._endpoint = endpoint
        self._search_source = search_source
        self._resource_type_filter = resource_type_filter
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    def search(self, query: str, max_results: int) -> list[WebSearchItem]:
        payload = {
            "messages": [{"role": "user", "content": query}],
            "search_source": self._search_source,
        }
        resource_filter = self._resource_filter_payload()
        if resource_filter:
            payload["resource_type_filter"] = resource_filter
        headers = {"Authorization": f"Bearer {self._bearer_token}"}
        with httpx.Client(
            timeout=self._timeout_seconds,
            transport=self._transport,
        ) as client:
            response = client.post(self._endpoint, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        return self._parse_items(data, max_results)

    def _resource_filter_payload(self) -> list[dict[str, str]]:
        normalized = self._resource_type_filter.strip().lower()
        if normalized in {"", "all", "web"}:
            return []
        if "," not in self._resource_type_filter:
            return [{"type": self._resource_type_filter}]
        return [
            {"type": item.strip()}
            for item in self._resource_type_filter.split(",")
            if item.strip()
        ]

    def _parse_items(self, data: object, max_results: int) -> list[WebSearchItem]:
        items: list[WebSearchItem] = []
        for node in self._walk(data):
            if not isinstance(node, dict):
                continue
            url = self._first_text(node, ("url", "link", "href", "source_url"))
            if not url or not url.startswith(("http://", "https://")):
                continue
            title = self._first_text(node, ("title", "name", "source", "site_name")) or url
            snippet = (
                self._first_text(node, ("snippet", "summary", "content", "text", "description"))
                or title
            )
            items.append(
                WebSearchItem(title=title, snippet=snippet, url=url, confidence=0.45)
            )
            if len(items) >= max_results:
                break
        return items

    def _walk(self, value: object) -> list[object]:
        nodes = [value]
        if isinstance(value, dict):
            for child in value.values():
                nodes.extend(self._walk(child))
        elif isinstance(value, list):
            for child in value:
                nodes.extend(self._walk(child))
        return nodes

    def _first_text(self, node: dict[object, object], keys: tuple[str, ...]) -> str | None:
        for key in keys:
            value = node.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None
