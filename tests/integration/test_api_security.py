from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.main import app
from app.config import get_settings
from app.database.base import Base
from app.database.session import get_db


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_business_routes_allow_local_development_without_api_key(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("APP_API_KEY", raising=False)
    monkeypatch.delenv("REQUIRE_API_KEY", raising=False)
    get_settings.cache_clear()
    engine = create_engine(f"sqlite:///{(tmp_path / 'security-dev.db').as_posix()}")
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_db] = _override_db(engine)

    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/admin/experts")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200


def test_business_routes_require_configured_api_key(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("APP_API_KEY", "test-secret")
    get_settings.cache_clear()
    engine = create_engine(f"sqlite:///{(tmp_path / 'security-key.db').as_posix()}")
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_db] = _override_db(engine)

    try:
        with TestClient(app) as client:
            missing = client.get("/api/v1/admin/experts")
            accepted = client.get("/api/v1/admin/experts", headers={"X-API-Key": "test-secret"})
    finally:
        app.dependency_overrides.clear()

    assert missing.status_code == 401
    assert accepted.status_code == 200


def test_production_requires_api_key_configuration(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("APP_API_KEY", raising=False)
    monkeypatch.delenv("REQUIRE_API_KEY", raising=False)
    get_settings.cache_clear()

    with TestClient(app) as client:
        health = client.get("/health/live")
        protected = client.get("/api/v1/admin/experts")

    assert health.status_code == 200
    assert protected.status_code == 503


def _override_db(engine):
    def override() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    return override
