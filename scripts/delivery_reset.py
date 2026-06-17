from __future__ import annotations

import argparse
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, Select, bindparam, create_engine, delete, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import (
    CaseInsight,
    CleanupAuditLog,
    ContentFeedback,
    GeneratedContent,
    GenerationSource,
    GenerationTask,
    MemoryEvent,
    MemoryEvidence,
    MemoryItem,
    RetrievalDocument,
    Script,
    ScriptMaterial,
    SearchResult,
    StyleSignal,
    SystemEvent,
    WritingAssistant,
    WritingCase,
    WritingExpert,
)

CONFIRMATION_PHRASE = "RESET_DELIVERY_DATA"


@dataclass(frozen=True)
class DeliveryResetTable:
    label: str
    model: type[Any]


DELIVERY_RESET_ORDER: tuple[DeliveryResetTable, ...] = (
    DeliveryResetTable("content_feedback", ContentFeedback),
    DeliveryResetTable("style_signals", StyleSignal),
    DeliveryResetTable("generation_sources", GenerationSource),
    DeliveryResetTable("generated_contents", GeneratedContent),
    DeliveryResetTable("generation_tasks", GenerationTask),
    DeliveryResetTable("search_results", SearchResult),
    DeliveryResetTable("retrieval_documents", RetrievalDocument),
    DeliveryResetTable("memory_evidences", MemoryEvidence),
    DeliveryResetTable("memory_events", MemoryEvent),
    DeliveryResetTable("memory_items", MemoryItem),
    DeliveryResetTable("case_insights", CaseInsight),
    DeliveryResetTable("writing_cases", WritingCase),
    DeliveryResetTable("script_materials", ScriptMaterial),
    DeliveryResetTable("scripts", Script),
    DeliveryResetTable("writing_experts", WritingExpert),
    DeliveryResetTable("writing_assistants", WritingAssistant),
    DeliveryResetTable("cleanup_audit_logs", CleanupAuditLog),
    DeliveryResetTable("system_events", SystemEvent),
)


def count_delivery_rows(session: Session) -> dict[str, int]:
    return {
        item.label: int(session.scalar(_count_statement(item.model)) or 0)
        for item in DELIVERY_RESET_ORDER
    }


def reset_delivery_data(session: Session, *, reset_identity: bool = True) -> dict[str, int]:
    before_counts = count_delivery_rows(session)
    for item in DELIVERY_RESET_ORDER:
        session.execute(delete(item.model))
    if reset_identity:
        _reset_identity_counters(session)
    session.commit()
    return before_counts


def create_sqlite_backup(database_url: str, backup_dir: Path) -> Path | None:
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or not url.database or url.database == ":memory:":
        return None
    source = Path(url.database)
    if not source.is_absolute():
        source = Path.cwd() / source
    source = source.resolve()
    if not source.exists():
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = backup_dir / f"{source.stem}-delivery-reset-{stamp}{source.suffix}"
    shutil.copy2(source, target)
    return target


def _count_statement(model: type[Any]) -> Select[tuple[int]]:
    return select(func.count()).select_from(model)


def _reset_identity_counters(session: Session) -> None:
    bind = session.get_bind()
    dialect = bind.dialect.name
    table_names = [item.label for item in DELIVERY_RESET_ORDER]
    if dialect == "sqlite":
        if _sqlite_sequence_exists(session):
            session.execute(
                text("DELETE FROM sqlite_sequence WHERE name IN :names").bindparams(
                    bindparam("names", tuple(table_names), expanding=True)
                )
            )
        return
    if dialect in {"mysql", "mariadb"}:
        for table_name in reversed(table_names):
            session.execute(text(f"ALTER TABLE {table_name} AUTO_INCREMENT = 1"))


def _sqlite_sequence_exists(session: Session) -> bool:
    result = session.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'")
    ).first()
    return result is not None


def build_engine() -> Engine:
    settings = get_settings()
    connect_args = (
        {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    )
    return create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare a clean delivery database by deleting all business/test data."
    )
    parser.add_argument("--execute", action="store_true", help="Actually delete delivery data.")
    parser.add_argument(
        "--confirm",
        default="",
        help=f"Required confirmation phrase for execution: {CONFIRMATION_PHRASE}",
    )
    parser.add_argument(
        "--i-have-backed-up",
        action="store_true",
        help="Required for non-SQLite databases because this script cannot create a MySQL backup.",
    )
    parser.add_argument(
        "--no-reset-identity",
        action="store_true",
        help="Do not reset auto-increment counters after deleting data.",
    )
    parser.add_argument(
        "--backup-dir",
        default="backups",
        help="Directory for automatic SQLite backups before execution.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = get_settings()
    engine = build_engine()
    with Session(engine) as session:
        before_counts = count_delivery_rows(session)
        _print_counts("Current delivery data", before_counts)
        if not args.execute:
            print(
                "\nDry run only. To execute, run with "
                f"--execute --confirm {CONFIRMATION_PHRASE}"
            )
            return 0
        if args.confirm != CONFIRMATION_PHRASE:
            print(f"\nRefused: confirmation phrase must be {CONFIRMATION_PHRASE}")
            return 2
        if not settings.database_url.startswith("sqlite") and not args.i_have_backed_up:
            print("\nRefused: non-SQLite reset requires --i-have-backed-up.")
            print("Create a MySQL backup first, then run this command again.")
            return 3
        backup_path = create_sqlite_backup(settings.database_url, Path(args.backup_dir))
        if backup_path:
            print(f"\nSQLite backup created: {backup_path}")
        elif settings.database_url.startswith("sqlite"):
            print("\nSQLite backup skipped: database file was not found or is in-memory.")
        deleted_counts = reset_delivery_data(session, reset_identity=not args.no_reset_identity)
        _print_counts("\nDeleted delivery data", deleted_counts)
        after_counts = count_delivery_rows(session)
        _print_counts("\nRemaining delivery data", after_counts)
    return 0


def _print_counts(title: str, counts: dict[str, int]) -> None:
    print(title)
    for name, count in counts.items():
        print(f"- {name}: {count}")


if __name__ == "__main__":
    raise SystemExit(main())
