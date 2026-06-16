from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.repositories.retrieval import RetrievalRepository
from app.services.retrieval_service import LocalSemanticRetriever
from app.services.search_service import SearchService
from app.tools.web_search import WebSearchItem


class ConflictProvider:
    name = "test"

    def search(self, query: str, max_results: int) -> list[WebSearchItem]:
        return [
            WebSearchItem(
                title="争议资料",
                snippet="据传这个剧本结局未知",
                url="https://example.com/conflict",
                confidence=0.2,
            )
        ]


def session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_search_service_marks_potential_conflict() -> None:
    db = session()

    result = SearchService(db, ConflictProvider()).search("童话镇", 1)[0]

    assert result.conflict_status == "potential_conflict"
    assert not result.is_verified


def test_local_semantic_retriever_returns_related_document() -> None:
    db = session()
    repository = RetrievalRepository(db)
    repository.index_document(
        source_type="case_insight",
        source_id=1,
        title="情感沉浸案例",
        text="适合情感沉浸玩家，开头强调告别和选择",
        tags=["情感", "沉浸"],
    )
    repository.index_document(
        source_type="case_insight",
        source_id=2,
        title="恐怖案例",
        text="走廊灯光忽明忽暗",
        tags=["恐怖"],
    )

    results = LocalSemanticRetriever(repository).search("情感告别", limit=1)

    assert results
    assert results[0].document.source_id == 1
    assert results[0].score > 0
