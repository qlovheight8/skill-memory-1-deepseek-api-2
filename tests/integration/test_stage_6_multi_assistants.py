import asyncio
import json
from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_llm_gateway
from app.api.main import app
from app.database.base import Base
from app.database.models.growth import MemoryItem
from app.database.repositories.assistants import AssistantRepository
from app.database.repositories.growth import GrowthRepository
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.assistants import WritingAssistantCreate
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
from app.workflows.copywriting import CopywritingWorkflow


class CapturingLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(content=json.dumps({"variants": ["one", "two", "three"]}), model="fake")


def create_session(tmp_path: Path) -> Session:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage6.db').as_posix()}")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_assistant_memories_are_isolated_in_generation(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    assistants = AssistantRepository(session)
    toutiao = assistants.create(
        WritingAssistantCreate(
            name="今日头条助手",
            platform="toutiao",
            default_word_count=1200,
            style_profile="强观点，短段落",
        )
    )
    wechat = assistants.create(
        WritingAssistantCreate(
            name="公众号助手",
            platform="wechat_mp",
            default_word_count=1800,
            style_profile="温和，有陪伴感",
        )
    )
    scripts = ScriptRepository(session)
    script = scripts.create(ScriptCreate(name="AI文章", summary="AI写作主题", tags=["情感"]))
    scripts.add_material(script.id, MaterialCreate(content="公开资料", source_title="测试资料"))
    growth = GrowthRepository(session)
    toutiao_memory = growth.create_memory(
        memory_type="style_preference",
        content="头条助手专属：开头必须强观点。",
        confidence=0.8,
        metadata_json={},
        evidence_type="manual",
        evidence_id=1,
        assistant_id=toutiao.id,
    )
    wechat_memory = growth.create_memory(
        memory_type="style_preference",
        content="公众号助手专属：像朋友聊天。",
        confidence=0.8,
        metadata_json={},
        evidence_type="manual",
        evidence_id=2,
        assistant_id=wechat.id,
    )
    growth.transition_memory(toutiao_memory.id, "active")
    growth.transition_memory(wechat_memory.id, "active")

    llm = CapturingLLM()
    result = asyncio.run(
        CopywritingWorkflow(session, llm).run(
            GenerationRequest(script_name="AI文章", assistant_id=toutiao.id)
        )
    )

    assert result.trace["assistant_id"] == toutiao.id
    assert result.trace["memory_ids"] == [toutiao_memory.id]
    assert "头条助手专属" in llm.messages[1].content
    assert "公众号助手专属" not in llm.messages[1].content


def test_assistant_api_filters_cases_and_candidate_memories(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage6-api.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = CapturingLLM
    try:
        with TestClient(app) as client:
            toutiao = client.post(
                "/api/v1/assistants",
                json={
                    "name": "今日头条文章写作助手",
                    "platform": "toutiao",
                    "default_word_count": 1200,
                    "style_profile": "观点鲜明，信息密度高",
                },
            )
            assert toutiao.status_code == 201
            toutiao_id = toutiao.json()["id"]
            wechat = client.post(
                "/api/v1/assistants",
                json={
                    "name": "公众号文章写作助手",
                    "platform": "wechat_mp",
                    "default_word_count": 1800,
                    "style_profile": "温和，有陪伴感",
                },
            ).json()

            case_response = client.post(
                "/api/v1/cases",
                json={
                    "assistant_id": toutiao_id,
                    "title": "头条优秀案例",
                    "content": "开头给冲突，三段内给观点，适合信息流阅读。",
                    "platform": "toutiao",
                    "script_tags": ["热点"],
                    "quality_score": 9,
                },
            )
            assert case_response.status_code == 201
            case_id = case_response.json()["id"]

            assert len(client.get(f"/api/v1/cases?assistant_id={toutiao_id}").json()) == 1
            assert len(client.get(f"/api/v1/cases?assistant_id={wechat['id']}").json()) == 0

            extraction = client.post(f"/api/v1/cases/{case_id}/extract")
            assert extraction.status_code == 200
            memory_id = extraction.json()["memory_id"]
            memory_ids = extraction.json()["memory_ids"]
            memories = client.get(f"/api/v1/memories?assistant_id={toutiao_id}").json()
            assert memory_id == memory_ids[0]
            assert {item["id"] for item in memories} == set(memory_ids)

        with Session(engine) as session:
            memory = session.scalar(select(MemoryItem).where(MemoryItem.id == memory_id))
            assert memory is not None
            assert memory.assistant_id == toutiao_id
    finally:
        app.dependency_overrides.clear()
