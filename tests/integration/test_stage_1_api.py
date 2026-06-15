import json
from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.dependencies import get_llm_gateway
from app.api.main import app
from app.database.base import Base
from app.database.session import get_db
from app.llm.schemas import ChatMessage, ChatResult


class FakeLLM:
    async def chat(self, messages: list[ChatMessage]) -> ChatResult:
        return ChatResult(
            content=json.dumps({"variants": ["版本一", "版本二", "版本三"]}),
            model="fake",
        )


def test_complete_stage_1_api_flow(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'api.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm_gateway] = FakeLLM
    try:
        with TestClient(app) as client:
            script_response = client.post(
                "/api/v1/scripts",
                json={"name": "童话镇", "summary": "关于告别的故事", "tags": ["情感"]},
            )
            assert script_response.status_code == 201
            script_id = script_response.json()["id"]

            material_response = client.post(
                f"/api/v1/scripts/{script_id}/materials",
                json={
                    "content": "适合喜欢沉浸体验的玩家",
                    "source_title": "店铺资料",
                    "is_verified": True,
                },
            )
            assert material_response.status_code == 201

            generation_response = client.post(
                "/api/v1/generations",
                json={"script_name": "童话镇", "variant_count": 3},
            )
            assert generation_response.status_code == 200
            generation = generation_response.json()
            assert generation["selected_expert"]["id"] == "emotion"
            assert len(generation["variants"]) == 3

            feedback_response = client.post(
                f"/api/v1/generated-contents/{generation['variants'][0]['id']}/feedback",
                json={"rating": "good", "reason_tags": ["开头好"]},
            )
            assert feedback_response.status_code == 201
    finally:
        app.dependency_overrides.clear()

