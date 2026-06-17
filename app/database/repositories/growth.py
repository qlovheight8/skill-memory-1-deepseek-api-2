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
        status: str | None = None,
    ) -> list[WritingCase]:
        statement = select(WritingCase)
        if assistant_id is not None:
            statement = statement.where(WritingCase.assistant_id == assistant_id)
        if expert_id is not None:
            statement = statement.where(WritingCase.expert_id == expert_id)
        if status:
            statement = statement.where(WritingCase.status == status)
        return list(self._session.scalars(statement.order_by(WritingCase.id.desc())))

    def transition_case(self, case_id: int, status: str) -> WritingCase:
        item = self._session.get(WritingCase, case_id)
        if not item:
            raise ValueError(f"Case not found: {case_id}")
        item.status = status
        self._session.commit()
        self._session.refresh(item)
        return item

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
        existing = self._find_duplicate_memory(
            content=content,
            memory_type=memory_type,
            scope=scope,
            assistant_id=assistant_id,
            expert_id=expert_id,
        )
        if existing:
            existing.evidence_count += 1
            existing.confidence = round(max(existing.confidence, confidence), 2)
            existing.metadata_json = {
                **existing.metadata_json,
                "last_duplicate_evidence": {
                    "evidence_type": evidence_type,
                    "evidence_id": evidence_id,
                },
            }
            self._session.add(
                MemoryEvidence(
                    memory_id=existing.id,
                    evidence_type=evidence_type,
                    evidence_id=evidence_id,
                    note=note,
                )
            )
            self._session.add(
                MemoryEvent(
                    memory_id=existing.id,
                    event_type="evidence_added",
                    from_status=existing.status,
                    to_status=existing.status,
                    note=note or "Duplicate memory merged into existing item.",
                )
            )
            self._session.commit()
            self._session.refresh(existing)
            return existing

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

    def _find_duplicate_memory(
        self,
        *,
        content: str,
        memory_type: str,
        scope: str,
        assistant_id: int | None,
        expert_id: int | None,
    ) -> MemoryItem | None:
        statement = select(MemoryItem).where(
            MemoryItem.content == content,
            MemoryItem.memory_type == memory_type,
            MemoryItem.scope == scope,
            MemoryItem.status != "deleted",
        )
        if assistant_id is None:
            statement = statement.where(MemoryItem.assistant_id.is_(None))
        else:
            statement = statement.where(MemoryItem.assistant_id == assistant_id)
        if expert_id is None:
            statement = statement.where(MemoryItem.expert_id.is_(None))
        else:
            statement = statement.where(MemoryItem.expert_id == expert_id)
        return self._session.scalar(statement.order_by(MemoryItem.id.desc()))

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
        limit: int = 8,
        topic: str | None = None,
        content_type: str | None = None,
        avoid_memory_ids: list[int] | None = None,
    ) -> list[MemoryItem]:
        statement = select(MemoryItem).where(MemoryItem.status == "active")
        if assistant_id is not None:
            statement = statement.where(MemoryItem.assistant_id == assistant_id)
        if expert_id is not None:
            statement = statement.where(
                or_(MemoryItem.expert_id.is_(None), MemoryItem.expert_id == expert_id)
            )
        candidates = list(self._session.scalars(statement.order_by(MemoryItem.id.desc()).limit(50)))
        candidates.sort(
            key=lambda item: self._memory_rank(
                item,
                expert_id=expert_id,
                topic=topic,
                content_type=content_type,
                avoid_memory_ids=avoid_memory_ids or [],
            ),
            reverse=True,
        )
        return candidates[:limit]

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

    def edit_memory(
        self,
        memory_id: int,
        *,
        content: str,
        note: str | None = None,
    ) -> MemoryItem:
        item = self._session.get(MemoryItem, memory_id)
        if not item:
            raise ValueError(f"Memory not found: {memory_id}")
        old_content = item.content
        item.content = content
        item.metadata_json = {
            **item.metadata_json,
            "last_review_edit": {
                "previous_content": old_content,
                "note": note,
            },
        }
        self._session.add(
            MemoryEvent(
                memory_id=item.id,
                event_type="content_edited",
                from_status=item.status,
                to_status=item.status,
                note=note or "Memory content edited during manual review.",
            )
        )
        self._session.commit()
        self._session.refresh(item)
        return item

    def merge_memory(
        self,
        memory_id: int,
        *,
        target_memory_id: int,
        note: str | None = None,
    ) -> MemoryItem:
        source = self._session.get(MemoryItem, memory_id)
        target = self._session.get(MemoryItem, target_memory_id)
        if not source:
            raise ValueError(f"Memory not found: {memory_id}")
        if not target:
            raise ValueError(f"Memory not found: {target_memory_id}")
        if source.id == target.id:
            raise ValueError("Cannot merge memory into itself")
        if (
            source.assistant_id != target.assistant_id
            or source.expert_id != target.expert_id
            or source.scope != target.scope
        ):
            raise ValueError("Cannot merge memories from different assistant, expert, or scope")
        target.evidence_count += source.evidence_count
        target.confidence = round(max(target.confidence, source.confidence), 2)
        target.metadata_json = {
            **target.metadata_json,
            "last_merged_memory_id": source.id,
        }
        previous = source.status
        source.status = "deprecated"
        source.metadata_json = {
            **source.metadata_json,
            "merged_into_memory_id": target.id,
        }
        self._session.add(
            MemoryEvent(
                memory_id=target.id,
                event_type="memory_merged",
                from_status=target.status,
                to_status=target.status,
                note=note or f"Memory {source.id} merged into this item.",
            )
        )
        self._session.add(
            MemoryEvent(
                memory_id=source.id,
                event_type="merged_into",
                from_status=previous,
                to_status="deprecated",
                note=note or f"Merged into memory {target.id}.",
            )
        )
        self._session.commit()
        self._session.refresh(target)
        return target

    def _memory_rank(
        self,
        item: MemoryItem,
        *,
        expert_id: int | None,
        topic: str | None,
        content_type: str | None,
        avoid_memory_ids: list[int],
    ) -> tuple[float, float, float, float, int, int]:
        expert_score = 1.0 if expert_id is not None and item.expert_id == expert_id else 0.0
        relevance_score = self._relevance_score(item, topic=topic, content_type=content_type)
        diversity_score = -0.3 if item.id in avoid_memory_ids else 0.0
        return (
            expert_score,
            relevance_score,
            diversity_score,
            item.confidence,
            item.evidence_count,
            item.id,
        )

    def _relevance_score(
        self,
        item: MemoryItem,
        *,
        topic: str | None,
        content_type: str | None,
    ) -> float:
        haystack = f"{item.memory_type} {item.scope} {item.content} {item.metadata_json}".lower()
        score = 0.0
        if content_type and content_type.lower() in haystack:
            score += 0.5
        for token in self._tokens(topic or ""):
            if token.lower() in haystack:
                score += 0.2
        return score

    def _tokens(self, value: str) -> list[str]:
        normalized = value.replace("《", " ").replace("》", " ")
        for char in ",，。！？!?;；:：/\\|_-()（）[]【】":
            normalized = normalized.replace(char, " ")
        return [token.strip() for token in normalized.split() if len(token.strip()) >= 2]
