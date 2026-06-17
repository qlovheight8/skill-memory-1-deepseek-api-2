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
from app.database.models.cleanup import CleanupAuditLog
from app.database.models.generation import GenerationTask, StyleSignal
from app.database.models.growth import MemoryEvent, MemoryEvidence, MemoryItem
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.database.repositories.growth import GrowthRepository
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.assistants import WritingAssistantCreate, WritingAssistantUpdate
from app.schemas.experts import WritingExpertCreate, WritingExpertUpdate
from app.schemas.generations import ArticleGenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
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


class MarkdownArticleLLM:
    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        return ChatResult(
            content="标题：问米恐怖文案\n正文：你以为问的是米，其实问的是心里最不敢说出口的秘密。",
            model="fake",
        )


class FencedJsonArticleLLM:
    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        return ChatResult(
            content=(
                "好的，以下是结果：\n"
                "```json\n"
                '{"标题": "问米沉浸式恐怖体验", "正文": "灯一暗，米粒落下，所有人都开始沉默。"}\n'
                "```"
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


def test_article_generation_accepts_markdown_or_fenced_json_output(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(name="剧本杀抖音助手", platform="script_kill")
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="恐怖类文案专家",
            expert_type="horror_script",
        )
    )

    markdown_result = asyncio.run(
        ArticleWorkflow(session, MarkdownArticleLLM()).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="《问米》",
                word_count=400,
            )
        )
    )
    assert markdown_result.titles == ["问米恐怖文案"]
    assert "最不敢说出口" in markdown_result.content

    fenced_result = asyncio.run(
        ArticleWorkflow(session, FencedJsonArticleLLM()).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="《问米》",
                word_count=400,
            )
        )
    )
    assert fenced_result.titles == ["问米沉浸式恐怖体验"]
    assert "米粒落下" in fenced_result.content


def test_inactive_assistant_or_expert_cannot_generate(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(name="停用助手", platform="toutiao", status="disabled")
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="热点新闻评论专家",
            expert_type="news_commentary",
        )
    )

    request = ArticleGenerationRequest(
        assistant_id=assistant.id,
        expert_id=expert.id,
        topic="AI写作工具进入本地生活行业",
    )
    try:
        asyncio.run(ArticleWorkflow(session, CapturingArticleLLM()).run(request))
    except ValueError as exc:
        assert "Assistant is not active" in str(exc)
    else:
        raise AssertionError("Disabled assistant should not generate")

    AssistantRepository(session).update(assistant.id, WritingAssistantUpdate(status="active"))
    ExpertRepository(session).update(
        expert.id,
        WritingExpertUpdate(status="disabled"),
    )
    try:
        asyncio.run(ArticleWorkflow(session, CapturingArticleLLM()).run(request))
    except ValueError as exc:
        assert "Expert is not active" in str(exc)
    else:
        raise AssertionError("Disabled expert should not generate")


def test_script_copywriting_uses_assistant_expert_and_script_materials(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(
            name="剧本杀抖音助手",
            platform="script_kill",
            style_profile="短视频口播感强，结尾自然邀约",
        )
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="情感本专家",
            expert_type="emotional_script",
            style_profile="抓住关系和遗憾感",
        )
    )
    script = ScriptRepository(session).create(
        ScriptCreate(name="童话镇", summary="一个关于选择和告别的情感本", tags=["情感"])
    )
    ScriptRepository(session).add_material(
        script.id,
        MaterialCreate(
            content="公开资料：适合喜欢沉浸关系和情绪拉扯的玩家。",
            spoiler_level="public",
            source_title="公开简介",
            is_verified=True,
        ),
    )
    ScriptRepository(session).add_material(
        script.id,
        MaterialCreate(
            content="真正结局是秘密",
            spoiler_level="spoiler",
            source_title="剧透资料",
            is_verified=True,
        ),
    )

    llm = CapturingArticleLLM()
    result = asyncio.run(
        ArticleWorkflow(session, llm).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="童话镇",
                script_name="童话镇",
                source_type="script",
                word_count=300,
                requirements="生成抖音推文标题和文案",
            )
        )
    )

    assert result.status == "completed"
    assert result.trace["source_type"] == "script"
    assert result.trace["script_id"] == script.id
    prompt = llm.messages[1].content
    assert "剧本杀抖音助手" in prompt
    assert "情感本专家" in prompt
    assert "公开资料" in prompt
    task = session.scalar(select(GenerationTask).where(GenerationTask.id == result.task_id))
    assert task is not None
    assert task.content_type == "script_copywriting"
    assert task.script_id == script.id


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


def test_memory_dedupe_and_soft_delete_lifecycle(tmp_path: Path) -> None:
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
    repository = GrowthRepository(session)
    first = repository.create_memory(
        memory_type="expert_style",
        scope="expert",
        content="开头先给明确判断。",
        confidence=0.55,
        metadata_json={},
        evidence_type="manual",
        evidence_id=1,
        assistant_id=assistant.id,
        expert_id=expert.id,
    )
    second = repository.create_memory(
        memory_type="expert_style",
        scope="expert",
        content="开头先给明确判断。",
        confidence=0.72,
        metadata_json={},
        evidence_type="feedback_diff",
        evidence_id=2,
        assistant_id=assistant.id,
        expert_id=expert.id,
    )

    assert second.id == first.id
    assert second.evidence_count == 2
    assert second.confidence == 0.72

    repository.transition_memory(first.id, "active")
    assert [item.id for item in repository.active_memories(assistant.id, expert.id)] == [first.id]
    repository.transition_memory(first.id, "deleted")
    assert repository.active_memories(assistant.id, expert.id) == []


def test_assistant_and_case_cleanup_lifecycle_api(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7-cleanup.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={"name": "待清理助手", "platform": "toutiao"},
            ).json()
            archived = client.post(f"/api/v1/assistants/{assistant['id']}/archive")
            assert archived.status_code == 200
            assert archived.json()["status"] == "archived"
            assert client.get("/api/v1/assistants?status=active").json() == []
            restored = client.post(f"/api/v1/assistants/{assistant['id']}/restore")
            assert restored.status_code == 200
            assert restored.json()["status"] == "disabled"

            active_assistant = client.patch(
                f"/api/v1/assistants/{assistant['id']}",
                json={"status": "active"},
            ).json()
            case_response = client.post(
                "/api/v1/cases",
                json={
                    "assistant_id": active_assistant["id"],
                    "memory_scope": "assistant",
                    "title": "待清理案例",
                    "content": "开头先给判断，再讲原因。",
                    "platform": "toutiao",
                    "quality_score": 8,
                },
            )
            assert case_response.status_code == 201
            case_id = case_response.json()["id"]
            assert case_response.json()["status"] == "active"
            deleted = client.post(f"/api/v1/cases/{case_id}/delete")
            assert deleted.status_code == 200
            assert deleted.json()["status"] == "deleted"
            assert client.get("/api/v1/cases?status=active").json() == []
            assert client.get("/api/v1/cases?status=deleted").json()[0]["id"] == case_id
            extraction = client.post(f"/api/v1/cases/{case_id}/extract")
            assert extraction.status_code == 400
            restored_case = client.post(f"/api/v1/cases/{case_id}/restore")
            assert restored_case.status_code == 200
            assert restored_case.json()["status"] == "disabled"
    finally:
        app.dependency_overrides.clear()


def test_permanent_delete_requires_clean_dependencies_and_confirmation(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7-permanent-delete.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={"name": "可永久删除助手", "platform": "toutiao"},
            ).json()
            client.post(f"/api/v1/assistants/{assistant['id']}/delete")
            preview = client.get(f"/api/v1/cleanup/assistants/{assistant['id']}/preview")
            assert preview.status_code == 200
            assert preview.json()["can_permanently_delete"] is True
            wrong_confirmation = client.post(
                f"/api/v1/cleanup/assistants/{assistant['id']}/permanent-delete",
                json={"confirmation": "delete"},
            )
            assert wrong_confirmation.status_code == 400
            deleted = client.post(
                f"/api/v1/cleanup/assistants/{assistant['id']}/permanent-delete",
                json={"confirmation": "永久删除", "reason": "误创建"},
            )
            assert deleted.status_code == 200
            assert deleted.json()["deleted"] is True
            assert client.get(f"/api/v1/assistants/{assistant['id']}").status_code == 404

            used_assistant = client.post(
                "/api/v1/assistants",
                json={"name": "已被引用助手", "platform": "toutiao"},
            ).json()
            expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": used_assistant["id"],
                    "name": "引用专家",
                    "expert_type": "news",
                },
            ).json()
            client.post(f"/api/v1/assistants/{used_assistant['id']}/delete")
            blocked_preview = client.get(
                f"/api/v1/cleanup/assistants/{used_assistant['id']}/preview"
            )
            assert blocked_preview.status_code == 200
            assert blocked_preview.json()["can_permanently_delete"] is False
            assert any(
                item["name"] == "experts" and item["count"] == 1
                for item in blocked_preview.json()["dependencies"]
            )
            blocked_delete = client.post(
                f"/api/v1/cleanup/assistants/{used_assistant['id']}/permanent-delete",
                json={"confirmation": "永久删除"},
            )
            assert blocked_delete.status_code == 409
            client.post(f"/api/v1/assistants/{used_assistant['id']}/restore")
            client.patch(
                f"/api/v1/assistants/{used_assistant['id']}",
                json={"status": "active"},
            )

            case_response = client.post(
                "/api/v1/cases",
                json={
                    "assistant_id": used_assistant["id"],
                    "expert_id": expert["id"],
                    "memory_scope": "expert",
                    "title": "被证据引用案例",
                    "content": "开头先给判断，再讲原因。",
                    "platform": "toutiao",
                },
            )
            assert case_response.status_code == 201
            extraction = client.post(f"/api/v1/cases/{case_response.json()['id']}/extract")
            assert extraction.status_code == 200
            client.post(f"/api/v1/cases/{case_response.json()['id']}/delete")
            case_preview = client.get(
                f"/api/v1/cleanup/cases/{case_response.json()['id']}/preview"
            )
            assert case_preview.status_code == 200
            assert case_preview.json()["can_permanently_delete"] is False

        with Session(engine) as session:
            audit = session.scalar(select(CleanupAuditLog))
            assert audit is not None
            assert audit.action == "permanent_delete"
            assert audit.reason == "误创建"
    finally:
        app.dependency_overrides.clear()


def test_deleted_memory_can_be_permanently_deleted_with_own_history(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7-memory-cleanup.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={"name": "记忆清理助手", "platform": "toutiao"},
            ).json()
            expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": assistant["id"],
                    "name": "记忆清理专家",
                    "expert_type": "news",
                },
            ).json()
            with Session(engine) as session:
                memory = GrowthRepository(session).create_memory(
                    memory_type="expert_style",
                    content="误创建的专家风格记忆",
                    confidence=0.25,
                    metadata_json={"source": "test"},
                    evidence_type="manual",
                    evidence_id=1,
                    scope="expert",
                    assistant_id=assistant["id"],
                    expert_id=expert["id"],
                )
                memory_id = memory.id

            deleted_memory = client.post(f"/api/v1/memories/{memory_id}/delete")
            assert deleted_memory.status_code == 200
            preview = client.get(f"/api/v1/cleanup/memories/{memory_id}/preview")
            assert preview.status_code == 200
            preview_body = preview.json()
            assert preview_body["can_permanently_delete"] is True
            dependencies = {item["name"]: item for item in preview_body["dependencies"]}
            assert dependencies["memory_evidences"]["count"] == 1
            assert dependencies["memory_evidences"]["blocking"] is False
            assert dependencies["memory_events"]["count"] == 2
            assert dependencies["memory_events"]["blocking"] is False

            deleted = client.post(
                f"/api/v1/cleanup/memories/{memory_id}/permanent-delete",
                json={"confirmation": "永久删除", "reason": "清理误创建记忆"},
            )
            assert deleted.status_code == 200
            assert deleted.json()["deleted"] is True

        with Session(engine) as session:
            assert session.get(MemoryItem, memory_id) is None
            assert list(
                session.scalars(select(MemoryEvidence).where(MemoryEvidence.memory_id == memory_id))
            ) == []
            assert list(
                session.scalars(select(MemoryEvent).where(MemoryEvent.memory_id == memory_id))
            ) == []
            audit = session.scalar(select(CleanupAuditLog).order_by(CleanupAuditLog.id.desc()))
            assert audit is not None
            assert audit.metadata_json["deleted_child_records"] == {
                "memory_evidences": 1,
                "memory_events": 2,
            }
    finally:
        app.dependency_overrides.clear()


def test_used_memory_is_blocked_from_permanent_delete(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage7-used-memory-cleanup.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={"name": "已使用记忆助手", "platform": "toutiao"},
            ).json()
            expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": assistant["id"],
                    "name": "已使用记忆专家",
                    "expert_type": "news",
                },
            ).json()
            with Session(engine) as session:
                memory = GrowthRepository(session).create_memory(
                    memory_type="expert_style",
                    content="已经参与生成的专家风格记忆",
                    confidence=0.8,
                    metadata_json={"source": "test"},
                    evidence_type="manual",
                    evidence_id=2,
                    scope="expert",
                    assistant_id=assistant["id"],
                    expert_id=expert["id"],
                )
                memory_id = memory.id
                session.add(
                    GenerationTask(
                        assistant_id=assistant["id"],
                        writing_expert_id=expert["id"],
                        content_type="article",
                        platform="toutiao",
                        user_instruction="测试",
                        selected_expert_id=str(expert["id"]),
                        selected_expert_version="db",
                        status="completed",
                        trace={"memory_ids": [memory_id]},
                    )
                )
                session.commit()

            client.post(f"/api/v1/memories/{memory_id}/delete")
            preview = client.get(f"/api/v1/cleanup/memories/{memory_id}/preview")
            assert preview.status_code == 200
            assert preview.json()["can_permanently_delete"] is False
            assert any(
                item["name"] == "generation_tasks" and item["count"] == 1 and item["blocking"]
                for item in preview.json()["dependencies"]
            )
            deleted = client.post(
                f"/api/v1/cleanup/memories/{memory_id}/permanent-delete",
                json={"confirmation": "永久删除"},
            )
            assert deleted.status_code == 409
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
