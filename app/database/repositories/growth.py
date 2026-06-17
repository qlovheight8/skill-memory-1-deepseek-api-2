from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database.models.growth import (
    CaseInsight,
    MemoryEvent,
    MemoryEvidence,
    MemoryItem,
    WritingCase,
)
from app.schemas.cases import CaseCreate


class GrowthRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_case(self, payload: CaseCreate) -> WritingCase:
        item = WritingCase(**payload.model_dump())
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def get_case(self, case_id: int) -> WritingCase | None:
        return self._session.get(WritingCase, case_id)

    def list_cases(
        self,
        assistant_id: int | None = None,
        expert_id: int | None = None,
    ) -> list[WritingCase]:
        statement = select(WritingCase)
        if assistant_id is not None:
            statement = statement.where(WritingCase.assistant_id == assistant_id)
        if expert_id is not None:
            statement = statement.where(WritingCase.expert_id == expert_id)
        return list(self._session.scalars(statement.order_by(WritingCase.id.desc())))

    def create_insight(
        self,
        *,
        case_id: int,
        summary: str,
        techniques: list[dict[str, object]],
        tone_tags: list[str],
        structure: dict[str, object],
        risks: list[str],
    ) -> CaseInsight:
        item = CaseInsight(
            case_id=case_id,
            summary=summary,
            techniques=techniques,
            tone_tags=tone_tags,
            structure=structure,
            risks=risks,
        )
        self._session.add(item)
        self._session.flush()
        return item

    def list_insights(self, case_id: int) -> list[CaseInsight]:
        statement = (
            select(CaseInsight).where(CaseInsight.case_id == case_id).order_by(CaseInsight.id)
        )
        return list(self._session.scalars(statement))

    def create_memory(
        self,
        *,
        memory_type: str,
        content: str,
        confidence: float,
        metadata_json: dict[str, object],
        evidence_type: str,
        evidence_id: int,
        note: str | None = None,
        scope: str = "store",
        assistant_id: int | None = None,
        expert_id: int | None = None,
    ) -> MemoryItem:
        item = MemoryItem(
            assistant_id=assistant_id,
            expert_id=expert_id,
            memory_type=memory_type,
            scope=scope,
            content=content,
            status="candidate",
            confidence=confidence,
            evidence_count=1,
            metadata_json=metadata_json,
        )
        self._session.add(item)
        self._session.flush()
        self._session.add(
            MemoryEvidence(
                memory_id=item.id,
                evidence_type=evidence_type,
                evidence_id=evidence_id,
                note=note,
            )
        )
        self._session.add(
            MemoryEvent(
                memory_id=item.id,
                event_type="created",
                from_status=None,
                to_status="candidate",
                note=note,
            )
        )
        self._session.commit()
        self._session.refresh(item)
        return item

    def list_memories(
        self,
        status: str | None = None,
        assistant_id: int | None = None,
        expert_id: int | None = None,
    ) -> list[MemoryItem]:
        statement = select(MemoryItem)
        if status:
            statement = statement.where(MemoryItem.status == status)
        if assistant_id is not None:
            statement = statement.where(MemoryItem.assistant_id == assistant_id)
        if expert_id is not None:
            statement = statement.where(MemoryItem.expert_id == expert_id)
        return list(self._session.scalars(statement.order_by(MemoryItem.id.desc())))

    def active_memories(
        self,
        assistant_id: int | None = None,
        expert_id: int | None = None,
    ) -> list[MemoryItem]:
        statement = select(MemoryItem).where(MemoryItem.status == "active")
        if assistant_id is not None:
            statement = statement.where(MemoryItem.assistant_id == assistant_id)
        if expert_id is not None:
            statement = statement.where(
                or_(MemoryItem.expert_id.is_(None), MemoryItem.expert_id == expert_id)
            )
        return list(self._session.scalars(statement.order_by(MemoryItem.id.desc())))

    def get_memory(self, memory_id: int) -> MemoryItem | None:
        return self._session.get(MemoryItem, memory_id)

    def transition_memory(self, memory_id: int, status: str, note: str | None = None) -> MemoryItem:
        item = self._session.get(MemoryItem, memory_id)
        if not item:
            raise ValueError(f"Memory not found: {memory_id}")
        previous = item.status
        item.status = status
        self._session.add(
            MemoryEvent(
                memory_id=item.id,
                event_type="status_changed",
                from_status=previous,
                to_status=status,
                note=note,
            )
        )
        self._session.commit()
        self._session.refresh(item)
        return item
