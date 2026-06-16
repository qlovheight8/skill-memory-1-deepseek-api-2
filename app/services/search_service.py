from sqlalchemy.orm import Session

from app.config import Settings
from app.database.models.retrieval import SearchResult
from app.database.repositories.retrieval import RetrievalRepository
from app.tools.web_search import (
    BaiduQianfanSearchProvider,
    DisabledSearchProvider,
    FixtureSearchProvider,
    WebSearchProvider,
)


def get_search_provider(settings: Settings) -> WebSearchProvider:
    if settings.web_search_provider == "fixture":
        return FixtureSearchProvider()
    if settings.web_search_provider in {"baidu", "baidu_qianfan"}:
        if not settings.baidu_qianfan_bearer_token:
            return DisabledSearchProvider()
        return BaiduQianfanSearchProvider(
            bearer_token=settings.baidu_qianfan_bearer_token,
            endpoint=settings.baidu_qianfan_search_endpoint,
            search_source=settings.baidu_qianfan_search_source,
            resource_type_filter=settings.baidu_qianfan_resource_type_filter,
            timeout_seconds=settings.web_search_timeout_seconds,
        )
    return DisabledSearchProvider()


class SearchService:
    def __init__(self, session: Session, provider: WebSearchProvider) -> None:
        self._repository = RetrievalRepository(session)
        self._provider = provider

    def search(self, query: str, max_results: int, persist: bool = True) -> list[SearchResult]:
        items = self._provider.search(query, max_results)
        results: list[SearchResult] = []
        for item in items:
            conflict_status = self._detect_conflict(item.snippet)
            if persist:
                results.append(
                    self._repository.create_search_result(
                        query=query,
                        title=item.title,
                        snippet=item.snippet,
                        url=item.url,
                        provider=self._provider.name,
                        confidence=item.confidence,
                        is_verified=False,
                        conflict_status=conflict_status,
                    )
                )
        return results

    def _detect_conflict(self, snippet: str) -> str:
        conflict_words = ("可能", "据传", "未知", "不确定", "争议")
        return "potential_conflict" if any(word in snippet for word in conflict_words) else "none"
