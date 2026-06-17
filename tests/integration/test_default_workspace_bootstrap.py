from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.api.main import app
from app.database.base import Base
from app.database.models.assistant import WritingAssistant, WritingExpert
from app.database.models.growth import MemoryItem, WritingCase
from app.database.session import get_db


def test_bootstrap_default_workspace_creates_clean_trainable_assistants(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{(tmp_path / 'default-workspace.db').as_posix()}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            response = client.post("/api/v1/assistants/bootstrap-defaults")
            assert response.status_code == 201
            body = response.json()
            assert len(body["assistants"]) == 2
            assert len(body["experts"]) == 4
            assert all(item["created"] for item in body["assistants"])
            assert all(item["created"] for item in body["experts"])

            repeated = client.post("/api/v1/assistants/bootstrap-defaults")
            assert repeated.status_code == 201
            repeated_body = repeated.json()
            assert len(repeated_body["assistants"]) == 2
            assert len(repeated_body["experts"]) == 4
            assert not any(item["created"] for item in repeated_body["assistants"])
            assert not any(item["created"] for item in repeated_body["experts"])

        with Session(engine) as session:
            assistants = list(session.scalars(select(WritingAssistant)))
            experts = list(session.scalars(select(WritingExpert)))
            assert {item.name for item in assistants} == {
                "今日头条八卦文章助手",
                "剧本杀文案助手",
            }
            assert len(experts) == 4
            assert all(item.status == "active" for item in assistants + experts)
            assert session.scalars(select(WritingCase)).all() == []
            assert session.scalars(select(MemoryItem)).all() == []
            gossip = next(item for item in assistants if item.platform == "toutiao")
            assert gossip.metadata_json["assistant_kind"] == "toutiao_gossip"
            assert "不得编造未证实爆料" in gossip.forbidden_rules
    finally:
        app.dependency_overrides.clear()
