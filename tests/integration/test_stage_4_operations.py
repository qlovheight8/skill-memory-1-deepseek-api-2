import json
from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_llm_gateway
from app.api.main import app
from app.database.base import Base
from app.database.models.generation import StyleSignal
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult


class FakeLLM:
    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        self.messages = messages
        return ChatResult(
            content=json.dumps({"variants": ["copy one", "copy two", "copy three"]}),
            model="fake",
        )


def test_feedback_creates_style_signal_and_admin_dashboard(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage4.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = FakeLLM
    try:
        with TestClient(app) as client:
            script = client.post(
                "/api/v1/scripts",
                json={
                    "name": "Funny Script",
                    "summary": "A light party story",
                    "tags": ["comedy"],
                },
            ).json()
            client.post(
                f"/api/v1/scripts/{script['id']}/materials",
                json={
                    "content": "Use a relaxed party tone.",
                    "source_title": "Store note",
                },
            )
            generation = client.post(
                "/api/v1/generations",
                json={
                    "script_name": "Funny Script",
                    "expert_id": "comedy",
                    "variant_count": 3,
                },
            ).json()
            feedback_response = client.post(
                f"/api/v1/generated-contents/{generation['variants'][0]['id']}/feedback",
                json={
                    "rating": "good",
                    "reason_tags": ["hook_strong", "tone_match"],
                    "comment": "Works for the store.",
                },
            )
            assert feedback_response.status_code == 201

            dashboard = client.get("/api/v1/admin/dashboard")
            assert dashboard.status_code == 200
            payload = dashboard.json()
            assert payload["counts"]["feedback"] == 1
            assert payload["feedback_by_rating"]["good"] == 1
            assert payload["expert_signals"][0]["expert_id"] == "comedy"
            assert payload["expert_signals"][0]["score"] == 1.0

            experts = client.get("/api/v1/admin/experts")
            assert experts.status_code == 200
            comedy = next(item for item in experts.json() if item["id"] == "comedy")
            assert comedy["task_count"] == 1
            assert comedy["positive_signals"] == 1

        with Session(engine) as session:
            signal = session.scalar(select(StyleSignal))
            assert signal is not None
            assert signal.expert_id == "comedy"
            assert signal.signal_type == "positive"
    finally:
        app.dependency_overrides.clear()


def test_admin_bulk_memory_transition_and_route_preview(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'stage4-admin.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        memory = GrowthRepository(session).create_memory(
            memory_type="store_preference",
            content="Prefer short hooks.",
            confidence=0.6,
            metadata_json={},
            evidence_type="manual_seed",
            evidence_id=1,
        )
        memory_id = memory.id

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            transition = client.post(
                "/api/v1/admin/memories/bulk-transition",
                json={"memory_ids": [memory_id, 9999], "action": "approve"},
            )
            assert transition.status_code == 200
            assert transition.json()["updated"][0]["status"] == "active"
            assert transition.json()["not_found"] == [9999]

            preview = client.post(
                "/api/v1/admin/experts/route-preview",
                json={"requested_expert_id": "comedy"},
            )
            assert preview.status_code == 200
            assert preview.json()["selected_expert"]["id"] == "comedy"
    finally:
        app.dependency_overrides.clear()
