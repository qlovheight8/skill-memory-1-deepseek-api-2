import asyncio
import json
from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.api.main import app
from app.database.base import Base
from app.database.models.generation import GenerationTask
from app.database.models.growth import MemoryEvent, MemoryItem
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.assistants import WritingAssistantCreate
from app.schemas.experts import WritingExpertCreate
from app.schemas.generations import ArticleGenerationRequest
from app.workflows.article import ArticleWorkflow


class DiversityCapturingLLM:
    def __init__(self) -> None:
        self.messages: list[list[ChatMessage]] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages.append(messages)
        return ChatResult(
            content=json.dumps(
                {
                    "titles": ["同一个爆点标题"],
                    "content": "第一段先给判断。\n第二段讲公开信息。\n第三段引导评论。",
                },
                ensure_ascii=False,
            ),
            model="fake",
        )


def test_memory_governance_detects_duplicate_conflict_and_edit_approval(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'v18-governance.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            assistant = client.post(
                "/api/v1/assistants",
                json={"name": "治理测试助手", "platform": "今日头条"},
            ).json()
            expert = client.post(
                "/api/v1/experts",
                json={
                    "assistant_id": assistant["id"],
                    "name": "治理测试专家",
                    "expert_type": "恐怖",
                },
            ).json()
            with Session(engine) as session:
                repository = GrowthRepository(session)
                base = repository.create_memory(
                    memory_type="expert_style",
                    scope="expert",
                    content="标题要强冲突，开头先给判断，再讲公开资料。",
                    confidence=0.74,
                    metadata_json={},
                    evidence_type="manual",
                    evidence_id=1,
                    assistant_id=assistant["id"],
                    expert_id=expert["id"],
                )
                near_duplicate = repository.create_memory(
                    memory_type="expert_style",
                    scope="expert",
                    content="开头先给判断，标题要强冲突，然后再讲公开资料。",
                    confidence=0.55,
                    metadata_json={},
                    evidence_type="manual",
                    evidence_id=2,
                    assistant_id=assistant["id"],
                    expert_id=expert["id"],
                )
                conflict = repository.create_memory(
                    memory_type="expert_style",
                    scope="expert",
                    content="标题避免标题党，语气要克制真实。",
                    confidence=0.55,
                    metadata_json={},
                    evidence_type="manual",
                    evidence_id=3,
                    assistant_id=assistant["id"],
                    expert_id=expert["id"],
                )
                base_id = base.id
                duplicate_id = near_duplicate.id
                conflict_id = conflict.id

            response = client.get(
                f"/api/v1/admin/memories/governance?status=candidate"
                f"&assistant_id={assistant['id']}&expert_id={expert['id']}"
            )
            assert response.status_code == 200
            items = {item["id"]: item for item in response.json()}
            assert duplicate_id != base_id
            assert items[conflict_id]["quality_score"] >= 45
            assert items[conflict_id]["conflict_warnings"]
            assert items[duplicate_id]["duplicate_warnings"]

            edited = client.post(
                f"/api/v1/memories/{conflict_id}/review",
                json={
                    "action": "edit_approve",
                    "content": "标题避免标题党；开头用公开事实做钩子，先给判断再解释原因。",
                    "note": "人工改成可执行规则",
                },
            )
            assert edited.status_code == 200
            assert edited.json()["status"] == "active"

        with Session(engine) as session:
            memory = session.get(MemoryItem, conflict_id)
            assert memory is not None
            assert memory.status == "active"
            assert "公开事实" in memory.content
            events = list(
                session.scalars(
                    select(MemoryEvent)
                    .where(MemoryEvent.memory_id == conflict_id)
                    .order_by(MemoryEvent.id)
                )
            )
            assert any(item.event_type == "content_edited" for item in events)
    finally:
        app.dependency_overrides.clear()


def test_article_generation_records_diversity_and_avoids_recent_patterns(tmp_path: Path) -> None:
    session = Session(create_engine(f"sqlite:///{(tmp_path / 'v18-diversity.db').as_posix()}"))
    Base.metadata.create_all(session.get_bind())
    assistant = AssistantRepository(session).create(
        WritingAssistantCreate(name="去重测试助手", platform="抖音")
    )
    expert = ExpertRepository(session).create(
        WritingExpertCreate(
            assistant_id=assistant.id,
            name="去重测试专家",
            expert_type="搞笑",
        )
    )
    memory_a = GrowthRepository(session).create_memory(
        memory_type="expert_style",
        scope="expert",
        content="开头先给强判断，再讲三个公开事实。",
        confidence=0.8,
        metadata_json={},
        evidence_type="manual",
        evidence_id=1,
        assistant_id=assistant.id,
        expert_id=expert.id,
    )
    GrowthRepository(session).transition_memory(memory_a.id, "active")

    llm = DiversityCapturingLLM()
    first = asyncio.run(
        ArticleWorkflow(session, llm).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="本地门店 AI 工具",
            )
        )
    )
    second = asyncio.run(
        ArticleWorkflow(session, llm).run(
            ArticleGenerationRequest(
                assistant_id=assistant.id,
                expert_id=expert.id,
                topic="本地门店 AI 工具",
            )
        )
    )

    first_fingerprint = first.trace["diversity_fingerprint"]
    second_avoidance = second.trace["diversity_avoidance"]
    assert isinstance(first_fingerprint, dict)
    assert isinstance(second_avoidance, dict)
    assert first_fingerprint["title_patterns"]
    assert second_avoidance["avoid_recent_title_patterns"]
    assert memory_a.id in second_avoidance["recently_used_memory_ids"]
    second_prompt = llm.messages[-1][1].content
    assert "diversity_avoidance" in second_prompt

    task = session.scalar(select(GenerationTask).where(GenerationTask.id == second.task_id))
    assert task is not None
    task_fingerprint = task.trace["diversity_fingerprint"]
    assert isinstance(task_fingerprint, dict)
    assert task_fingerprint["structure_signature"] == "S-S-S"


def test_chinese_platform_and_expert_type_are_normalized_in_metadata(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'v18-labels.db').as_posix()}")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        assistant = AssistantRepository(session).create(
            WritingAssistantCreate(name="中文平台助手", platform="抖音")
        )
        expert = ExpertRepository(session).create(
            WritingExpertCreate(
                assistant_id=assistant.id,
                name="中文类型专家",
                expert_type="恐怖",
            )
        )
        assistant_metadata = assistant.metadata_json
        expert_metadata = expert.metadata_json

    assert assistant_metadata["normalized_platform"] == "douyin"
    assert expert_metadata["normalized_expert_type"] == "horror"
