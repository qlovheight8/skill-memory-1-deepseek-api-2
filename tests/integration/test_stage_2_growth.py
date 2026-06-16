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
from app.database.models.growth import MemoryItem, WritingCase
from app.database.repositories.growth import GrowthRepository
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult
from app.schemas.generations import GenerationRequest
from app.schemas.scripts import MaterialCreate, ScriptCreate
from app.workflows.copywriting import CopywritingWorkflow


class CapturingLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(
            content=json.dumps({"variants": ["版本一", "版本二", "版本三"]}),
            model="fake",
        )


def create_session(tmp_path: Path) -> Session:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage2.db').as_posix()}")
    Base.metadata.create_all(engine)
    return Session(engine)


def seed_script(session: Session) -> None:
    scripts = ScriptRepository(session)
    script = scripts.create(ScriptCreate(name="童话镇", summary="情感故事", tags=["情感"]))
    scripts.add_material(
        script.id,
        MaterialCreate(content="适合沉浸玩家", source_title="店铺资料", is_verified=True),
    )


def test_candidate_memory_does_not_affect_generation_until_approved(tmp_path: Path) -> None:
    session = create_session(tmp_path)
    seed_script(session)
    growth = GrowthRepository(session)
    memory = growth.create_memory(
        memory_type="store_preference",
        content="必须使用非常克制的店铺口吻",
        confidence=0.7,
        metadata_json={},
        evidence_type="case_insight",
        evidence_id=1,
    )

    llm = CapturingLLM()
    asyncio.run(CopywritingWorkflow(session, llm).run(GenerationRequest(script_name="童话镇")))
    assert "非常克制" not in llm.messages[1].content

    growth.transition_memory(memory.id, "active", note="测试批准")
    llm = CapturingLLM()
    result = asyncio.run(
        CopywritingWorkflow(session, llm).run(GenerationRequest(script_name="童话镇"))
    )

    assert "非常克制" in llm.messages[1].content
    assert result.trace["memory_ids"] == [memory.id]


def test_cases_api_extracts_insight_and_candidate_memory(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'api-stage2.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = CapturingLLM
    try:
        with TestClient(app) as client:
            case_response = client.post(
                "/api/v1/cases",
                json={
                    "title": "优秀抖音案例",
                    "content": "如果你今晚要告别过去，你会来吗？适合情感玩家。一起组队。",
                    "platform": "douyin",
                    "script_tags": ["情感"],
                    "quality_score": 9,
                },
            )
            assert case_response.status_code == 201
            case_id = case_response.json()["id"]

            extraction_response = client.post(f"/api/v1/cases/{case_id}/extract")
            assert extraction_response.status_code == 200
            memory_id = extraction_response.json()["memory_id"]
            assert extraction_response.json()["memory_status"] == "candidate"

            memories_response = client.get("/api/v1/memories?status=candidate")
            assert memories_response.status_code == 200
            assert any(item["id"] == memory_id for item in memories_response.json())

            approve_response = client.post(f"/api/v1/memories/{memory_id}/approve")
            assert approve_response.status_code == 200
            assert approve_response.json()["status"] == "active"

            stored_case = Session(engine).scalar(
                select(WritingCase).where(WritingCase.id == case_id)
            )
            assert stored_case is not None
            assert "告别过去" in stored_case.content
    finally:
        app.dependency_overrides.clear()


def test_feedback_api_creates_candidate_memory_without_activating(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'feedback-stage2.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = CapturingLLM
    try:
        with TestClient(app) as client:
            script = client.post(
                "/api/v1/scripts",
                json={"name": "夜校", "summary": "恐怖故事", "tags": ["恐怖"]},
            ).json()
            client.post(
                f"/api/v1/scripts/{script['id']}/materials",
                json={"content": "适合微恐玩家", "source_title": "店铺资料"},
            )
            generation = client.post(
                "/api/v1/generations",
                json={"script_name": "夜校", "variant_count": 3},
            ).json()
            response = client.post(
                f"/api/v1/generated-contents/{generation['variants'][0]['id']}/feedback",
                json={
                    "rating": "good",
                    "reason_tags": ["语气不符"],
                    "edited_content": "更短、更克制的版本",
                },
            )
            assert response.status_code == 201

        with Session(engine) as session:
            memories = list(session.scalars(select(MemoryItem)))
            assert len(memories) == 1
            assert memories[0].status == "candidate"
            assert memories[0].memory_type == "store_preference"
    finally:
        app.dependency_overrides.clear()
