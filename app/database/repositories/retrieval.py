import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.generation import GenerationSource
from app.database.models.retrieval import RetrievalDocument, SearchResult


class RetrievalRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_search_result(
        self,
        *,
        query: str,
        title: str,
        snippet: str,
        url: str,
        provider: str,
        confidence: float,
        is_verified: bool = False,
        conflict_status: str = "unchecked",
        metadata_json: dict[str, object] | None = None,
    ) -> SearchResult:
        item = SearchResult(
            query=query,
            title=title,
            snippet=snippet,
            url=url,
            provider=provider,
            confidence=confidence,
            is_verified=is_verified,
            conflict_status=conflict_status,
            metadata_json=metadata_json or {},
        )
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def list_search_results(self, query: str | None = None) -> list[SearchResult]:
        statement = select(SearchResult)
        if query:
            statement = statement.where(SearchResult.query == query)
        return list(self._session.scalars(statement.order_by(SearchResult.id.desc())))

    def index_document(
        self,
        *,
        source_type: str,
        source_id: int,
        title: str,
        text: str,
        tags: list[str],
    ) -> RetrievalDocument:
        hash_input = f"{source_type}:{source_id}:{title}:{text}"
        content_hash = hashlib.sha256(hash_input.encode()).hexdigest()
        existing = self._session.scalar(
            select(RetrievalDocument).where(RetrievalDocument.content_hash == content_hash)
        )
        if existing:
            return existing
        item = RetrievalDocument(
            source_type=source_type,
            source_id=source_id,
            title=title,
            text=text,
            tags=tags,
            content_hash=content_hash,
        )
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def documents(self) -> list[RetrievalDocument]:
        return list(self._session.scalars(select(RetrievalDocument).order_by(RetrievalDocument.id)))

    def add_generation_source(
        self,
        *,
        task_id: int,
        source_type: str,
        source_id: int,
        title: str,
        url: str | None,
        confidence: float | None,
    ) -> GenerationSource:
        item = GenerationSource(
            task_id=task_id,
            source_type=source_type,
            source_id=source_id,
            title=title,
            url=url,
            confidence=confidence,
        )
        self._session.add(item)
        self._session.flush()
        return item
