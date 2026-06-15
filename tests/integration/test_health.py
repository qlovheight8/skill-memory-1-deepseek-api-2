from fastapi.testclient import TestClient

from app.api.main import app
from app.database.base import Base
from app.database.session import get_engine


def test_liveness() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_checks_database() -> None:
    Base.metadata.create_all(get_engine())

    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["checks"]["database"] == "ok"

