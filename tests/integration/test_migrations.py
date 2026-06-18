from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


def test_initial_migration_upgrades_and_downgrades(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "migration-test.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    from app.config import get_settings

    get_settings.cache_clear()


def test_v19_case_metadata_migrates_existing_rows_and_rolls_back(
    tmp_path: Path,
    monkeypatch,
) -> None:
    database_path = tmp_path / "migration-v19-existing.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    from app.config import get_settings

    get_settings.cache_clear()
    config = Config("alembic.ini")
    command.upgrade(config, "0009")
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO writing_cases (
                    assistant_id, expert_id, memory_scope, title, content, platform,
                    script_tags, source_type, source_url, quality_score, status
                ) VALUES (
                    NULL, NULL, 'global', 'old case', 'old content', 'custom',
                    '[]', 'manual', NULL, 8, 'active'
                )
                """
            )
        )

    command.upgrade(config, "0010")
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT learning_focus, review_note, rights_status "
                "FROM writing_cases WHERE title = 'old case'"
            )
        ).one()
    assert row.learning_focus == "[]"
    assert row.review_note is None
    assert row.rights_status == "unknown"

    command.downgrade(config, "0009")
    columns = {column["name"] for column in inspect(engine).get_columns("writing_cases")}
    assert "learning_focus" not in columns
    assert "review_note" not in columns
    assert "rights_status" not in columns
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
    case_columns = {column["name"] for column in inspector.get_columns("writing_cases")}
    assert {"learning_focus", "review_note", "rights_status"} <= case_columns

    command.downgrade(config, "base")
    inspector = inspect(create_engine(database_url))
    assert "system_events" not in inspector.get_table_names()

    get_settings.cache_clear()
