import asyncio
import json
from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_llm_gateway, get_web_search_provider
from app.api.main import app
from app.database.base import Base
from app.database.models.generation import GenerationSource
from app.database.models.retrieval import SearchResult
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
from app.tools.web_search import WebSearchItem
from app.workflows.copywriting import CopywritingWorkflow


class FakeLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(
            content=json.dumps({"variants": ["版本一", "版本二", "版本三"]}, ensure_ascii=False),
            model="fake",
        )


class CountingSearchProvider:
    name = "test"

    def __init__(self, conflict: bool = False) -> None:
        self.calls = 0
        self.conflict = conflict

    def search(self, query: str, max_results: int) -> list[WebSearchItem]:
        self.calls += 1
        snippet = "据传资料存在争议" if self.conflict else "适合喜欢童话反转和情感沉浸的玩家"
        return [
            WebSearchItem(
                title=f"{query} 联网资料",
                snippet=snippet,
                url="https://example.com/source",
                confidence=0.35,
            )
        ]


def create_session(tmp_path: Path) -> Session:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage3.db').as_posix()}")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_generation_searches_only_when_public_material_missing(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    scripts = ScriptRepository(session)
    script = scripts.create(ScriptCreate(name="童话镇", summary="情感故事", tags=["情感"]))
    scripts.add_material(script.id, MaterialCreate(content="本地公开资料", source_title="店铺资料"))
    search = CountingSearchProvider()
    llm = FakeLLM()

    result = asyncio.run(
        CopywritingWorkflow(session, llm, search).run(
            GenerationRequest(script_name="童话镇", allow_web_search=True)
        )
    )

    assert search.calls == 0
    assert result.trace["search_result_ids"] == []


def test_generation_uses_search_when_allowed_and_material_missing(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    ScriptRepository(session).create(
        ScriptCreate(name="空资料本", summary="情感故事", tags=["情感"])
    )
    search = CountingSearchProvider()
    llm = FakeLLM()

    result = asyncio.run(
        CopywritingWorkflow(session, llm, search).run(
            GenerationRequest(script_name="空资料本", allow_web_search=True)
        )
    )

    assert search.calls == 1
    assert result.trace["search_result_ids"]
    assert "未验证联网资料" in llm.messages[1].content
    assert session.scalar(select(GenerationSource)) is not None
    assert session.scalar(select(SearchResult)) is not None


def test_conflicting_search_result_is_excluded_from_writer_context(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    ScriptRepository(session).create(ScriptCreate(name="争议本", summary="情感故事", tags=["情感"]))
    search = CountingSearchProvider(conflict=True)
    llm = FakeLLM()

    result = asyncio.run(
        CopywritingWorkflow(session, llm, search).run(
            GenerationRequest(script_name="争议本", allow_web_search=True)
        )
    )

    assert result.warnings == ["联网资料存在潜在冲突，已从写作上下文排除"]
    assert "据传资料存在争议" not in llm.messages[1].content


def test_search_and_similarity_api_flow(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'api-stage3.db').as_posix()}")
    Base.metadata.create_all(engine)
    search_provider = CountingSearchProvider()

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = FakeLLM
    app.dependency_overrides[get_web_search_provider] = lambda: search_provider
    try:
        with TestClient(app) as client:
            search_response = client.post(
                "/api/v1/search/query",
                json={"query": "童话镇", "max_results": 1},
            )
            assert search_response.status_code == 200
            assert search_response.json()[0]["provider"] == "test"

            document_response = client.post(
                "/api/v1/search/documents",
                json={
                    "source_type": "case_insight",
                    "source_id": 1,
                    "title": "情感案例",
                    "text": "情感沉浸 告别 选择",
                    "tags": ["情感"],
                },
            )
            assert document_response.status_code == 200

            similar_response = client.get("/api/v1/search/similar?query=情感告别")
            assert similar_response.status_code == 200
            assert similar_response.json()[0]["document"]["source_id"] == 1
    finally:
        app.dependency_overrides.clear()
