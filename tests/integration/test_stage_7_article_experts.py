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
from app.database.models.generation import GenerationTask, StyleSignal
from app.database.models.growth import MemoryItem
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.assistants import WritingAssistantCreate
from app.schemas.experts import WritingExpertCreate
from app.schemas.generations import ArticleGenerationRequest
from app.tools.web_search import WebSearchItem
from app.workflows.article import ArticleWorkflow


class CapturingArticleLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(
            content=json.dumps(
                {
                    "titles": ["AI工具正在改变本地门店获客"],
                    "content": "这是一篇今日头条风格的测试文章。",
                },
                ensure_ascii=False,
            ),
            model="fake",
        )


class FailingSearchProvider:
    name = "failing"

    def search(self, query: str, max_results: int):
        raise RuntimeError("search quota exhausted")


class PoisonedSearchProvider:
    name = "poisoned"

    def search(self, query: str, max_results: int):
        return [
            WebSearchItem(
                title=None,
                snippet="bad result",
                url="https://example.com/bad",
                confidence=0.1,
            )
        ]


def create_session(tmp_path: Path) -> Session:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7.db').as_posix()}")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_article_generation_uses_assistant_and_expert_memories(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(
            name="今日头条新闻助手",
            platform="toutiao",
            default_word_count=1200,
            style_profile="信息密度高，观点明确",
        )
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="热点新闻评论专家",
            expert_type="news_commentary",
            style_profile="先给结论，再展开背景和影响",
        )
    )
    other_expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="轻松搞笑专家",
            expert_type="comedy",
            style_profile="轻松幽默",
        )
    )
    growth = GrowthRepository(session)
    assistant_memory = growth.create_memory(
        memory_type="assistant_style",
        scope="assistant",
        content="助手级记忆：标题要像今日头条信息流。",
        confidence=0.8,
        metadata_json={},
        evidence_type="manual",
        evidence_id=1,
        assistant_id=assistant.id,
    )
    expert_memory = growth.create_memory(
        memory_type="expert_style",
        scope="expert",
        content="专家级记忆：开头先抛出明确判断。",
        confidence=0.8,
        metadata_json={},
        evidence_type="manual",
        evidence_id=2,
        assistant_id=assistant.id,
        expert_id=expert.id,
    )
    other_memory = growth.create_memory(
        memory_type="expert_style",
        scope="expert",
        content="其他专家记忆：每段都要加笑点。",
        confidence=0.8,
        metadata_json={},
        evidence_type="manual",
        evidence_id=3,
        assistant_id=assistant.id,
        expert_id=other_expert.id,
    )
    for memory in (assistant_memory, expert_memory, other_memory):
        growth.transition_memory(memory.id, "active")

    llm = CapturingArticleLLM()
    result = asyncio.run(
        ArticleWorkflow(session, llm).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="AI写作工具进入本地生活行业",
                word_count=900,
            )
        )
    )

    assert result.assistant_id == assistant.id
    assert result.expert_id == expert.id
    assert result.titles == ["AI工具正在改变本地门店获客"]
    assert result.trace["memory_ids"] == [expert_memory.id, assistant_memory.id]
    prompt = llm.messages[1].content
    assert "助手级记忆" in prompt
    assert "专家级记忆" in prompt
    assert "其他专家记忆" not in prompt
    task = session.scalar(select(GenerationTask).where(GenerationTask.id == result.task_id))
    assert task is not None
    assert task.script_id is None
    assert task.content_type == "article"
    assert task.writing_expert_id == expert.id


def test_article_generation_warns_when_web_search_fails(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(name="今日头条新闻助手", platform="toutiao")
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="热点新闻评论专家",
            expert_type="news_commentary",
        )
    )

    result = asyncio.run(
        ArticleWorkflow(session, CapturingArticleLLM(), FailingSearchProvider()).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="AI写作工具进入本地生活行业",
                word_count=900,
                allow_web_search=True,
            )
        )
    )

    assert result.status == "completed"
    assert any("联网搜索失败" in warning for warning in result.warnings)
    assert result.trace["search_result_ids"] == []


def test_article_generation_rolls_back_failed_search_persistence(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(name="今日头条新闻助手", platform="toutiao")
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="热点新闻评论专家",
            expert_type="news_commentary",
        )
    )

    result = asyncio.run(
        ArticleWorkflow(session, CapturingArticleLLM(), PoisonedSearchProvider()).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="AI写作工具进入本地生活行业",
                word_count=900,
                allow_web_search=True,
            )
        )
    )

    assert result.status == "completed"
    assert result.warnings
    assert result.trace["search_result_ids"] == []


def test_expert_case_feeding_and_feedback_growth_are_scoped(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7-api.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = CapturingArticleLLM
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={
                    "name": "今日头条新闻助手",
                    "platform": "toutiao",
                    "default_word_count": 1200,
                    "style_profile": "观点明确，信息密度高",
                },
            ).json()
            expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": assistant["id"],
                    "name": "热点新闻评论专家",
                    "expert_type": "news_commentary",
                    "style_profile": "先结论后分析",
                },
            ).json()
            case_response = client.post(
                "/api/v1/cases",
                json={
                    "assistant_id": assistant["id"],
                    "expert_id": expert["id"],
                    "memory_scope": "expert",
                    "title": "高赞新闻评论案例",
                    "content": "开头先给判断，再讲原因，最后提醒读者关注变化。",
                    "platform": "toutiao",
                    "script_tags": ["热点"],
                    "quality_score": 9,
                },
            )
            assert case_response.status_code == 201
            extraction = client.post(f"/api/v1/cases/{case_response.json()['id']}/extract")
            assert extraction.status_code == 200
            memory_id = extraction.json()["memory_id"]
            client.post(f"/api/v1/memories/{memory_id}/approve")

            generation = client.post(
                "/api/v1/articles/generate",
                json={
                    "assistant_id": assistant["id"],
                    "expert_id": expert["id"],
                    "topic": "AI写作工具进入本地生活行业",
                    "word_count": 900,
                },
            )
            assert generation.status_code == 200
            content_id = generation.json()["content_id"]
            feedback = client.post(
                f"/api/v1/generated-contents/{content_id}/feedback",
                json={
                    "rating": "good",
                    "reason_tags": ["开头好"],
                    "edited_content": "这是一篇更短、更有判断力的测试文章。",
                },
            )
            assert feedback.status_code == 201

        with Session(engine) as session:
            memories = list(session.scalars(select(MemoryItem).order_by(MemoryItem.id)))
            assert any(item.id == memory_id and item.expert_id == expert["id"] for item in memories)
            feedback_memory = memories[-1]
            assert feedback_memory.status == "candidate"
            assert feedback_memory.scope == "expert"
            assert feedback_memory.expert_id == expert["id"]
            signal = session.scalar(select(StyleSignal).order_by(StyleSignal.id.desc()))
            assert signal is not None
            assert signal.writing_expert_id == expert["id"]
    finally:
        app.dependency_overrides.clear()


def test_articles_api_does_not_500_when_search_persistence_fails(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7-search-api.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = CapturingArticleLLM
    app.dependency_overrides[get_web_search_provider] = PoisonedSearchProvider
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={"name": "今日头条新闻助手", "platform": "toutiao"},
            ).json()
            expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": assistant["id"],
                    "name": "热点新闻评论专家",
                    "expert_type": "news_commentary",
                },
            ).json()

            response = client.post(
                "/api/v1/articles/generate",
                json={
                    "assistant_id": assistant["id"],
                    "expert_id": expert["id"],
                    "topic": "AI写作工具进入本地生活行业",
                    "word_count": 900,
                    "allow_web_search": True,
                },
            )

        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "completed"
        assert payload["warnings"]
        assert payload["trace"]["search_result_ids"] == []
    finally:
        app.dependency_overrides.clear()
