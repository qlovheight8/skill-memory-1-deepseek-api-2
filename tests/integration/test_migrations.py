from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_initial_migration_upgrades_and_downgrades(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "migration-test.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    from app.config import get_settings

    get_settings.cache_clear()
    config = Config("alembic.ini")
    command.upgrade(config, "head")

    inspector = inspect(create_engine(database_url))
    assert "system_events" in inspector.get_table_names()
    assert "scripts" in inspector.get_table_names()
    assert "content_feedback" in inspector.get_table_names()
    assert "writing_cases" in inspector.get_table_names()
    assert "memory_items" in inspector.get_table_names()
    assert "search_results" in inspector.get_table_names()
    assert "retrieval_documents" in inspector.get_table_names()
    assert "generation_sources" in inspector.get_table_names()
    assert "style_signals" in inspector.get_table_names()
    assert "writing_assistants" in inspector.get_table_names()
    assert "writing_experts" in inspector.get_table_names()

    command.downgrade(config, "base")
    inspector = inspect(create_engine(database_url))
    assert "system_events" not in inspector.get_table_names()

    get_settings.cache_clear()
