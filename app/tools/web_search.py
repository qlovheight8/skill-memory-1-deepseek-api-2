from dataclasses import dataclass
from typing import Protocol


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

