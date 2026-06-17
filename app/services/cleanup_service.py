from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.database.models.assistant import WritingAssistant, WritingExpert
from app.database.models.cleanup import CleanupAuditLog
from app.database.models.generation import (
    GenerationTask,
    StyleSignal,
)
from app.database.models.growth import (
    CaseInsight,
    MemoryEvent,
    MemoryEvidence,
    MemoryItem,
    WritingCase,
)
from app.schemas.cleanup import CleanupDependency, CleanupPreviewResponse


@dataclass(frozen=True)
class ResourceSpec:
    model: type[WritingAssistant | WritingExpert | WritingCase | MemoryItem]
    label: str


RESOURCE_SPECS: dict[str, ResourceSpec] = {
    "assistants": ResourceSpec(WritingAssistant, "assistant"),
    "experts": ResourceSpec(WritingExpert, "expert"),
    "cases": ResourceSpec(WritingCase, "case"),
    "memories": ResourceSpec(MemoryItem, "memory"),
}


class CleanupService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def preview(self, resource_type: str, resource_id: int) -> CleanupPreviewResponse:
        self._require_resource(resource_type, resource_id)
        dependencies = self._dependencies(resource_type, resource_id)
        warnings = [
            "永久删除不可恢复；建议只删除误创建且从未被使用的数据。",
            "恢复回收站数据会先进入 disabled，避免误参与生成。",
        ]
        if resource_type == "memories":
            warnings.append("该记忆自己的 evidence 和 event 会随记忆一起永久删除。")
        return CleanupPreviewResponse(
            resource_type=resource_type,
            resource_id=resource_id,
            can_permanently_delete=not any(
                item.blocking and item.count > 0 for item in dependencies
            ),
            dependencies=dependencies,
            warnings=warnings,
        )

    def permanently_delete(
        self,
        resource_type: str,
        resource_id: int,
        *,
        reason: str | None = None,
    ) -> int:
        preview = self.preview(resource_type, resource_id)
        if not preview.can_permanently_delete:
            raise ValueError("Resource has blocking dependencies and cannot be permanently deleted")
        spec = RESOURCE_SPECS[resource_type]
        deleted_child_records: dict[str, int] = {}
        if resource_type == "memories":
            deleted_child_records = self._delete_memory_child_records(resource_id)
        self._session.execute(delete(spec.model).where(spec.model.id == resource_id))
        audit = CleanupAuditLog(
            resource_type=resource_type,
            resource_id=resource_id,
            action="permanent_delete",
            status="completed",
            reason=reason,
            metadata_json={
                "dependency_counts": {
                    item.name: item.count for item in preview.dependencies
                },
                "deleted_child_records": deleted_child_records,
            },
        )
        self._session.add(audit)
        self._session.commit()
        self._session.refresh(audit)
        return audit.id

    def _require_resource(self, resource_type: str, resource_id: int) -> object:
        spec = RESOURCE_SPECS.get(resource_type)
        if not spec:
            raise ValueError(f"Unsupported cleanup resource: {resource_type}")
        item = self._session.get(spec.model, resource_id)
        if not item:
            raise ValueError(f"Cleanup resource not found: {resource_type}/{resource_id}")
        return item

    def _dependencies(self, resource_type: str, resource_id: int) -> list[CleanupDependency]:
        if resource_type == "assistants":
            return [
                self._dep("experts", WritingExpert.assistant_id == resource_id),
                self._dep("cases", WritingCase.assistant_id == resource_id),
                self._dep("memories", MemoryItem.assistant_id == resource_id),
                self._dep("generation_tasks", GenerationTask.assistant_id == resource_id),
                self._dep("style_signals", StyleSignal.assistant_id == resource_id),
            ]
        if resource_type == "experts":
            return [
                self._dep("cases", WritingCase.expert_id == resource_id),
                self._dep("memories", MemoryItem.expert_id == resource_id),
                self._dep("generation_tasks", GenerationTask.writing_expert_id == resource_id),
                self._dep("style_signals", StyleSignal.writing_expert_id == resource_id),
            ]
        if resource_type == "cases":
            return [
                self._dep("case_insights", CaseInsight.case_id == resource_id),
                self._dep(
                    "memory_evidences",
                    (MemoryEvidence.evidence_type == "case_insight")
                    & (
                        MemoryEvidence.evidence_id.in_(
                            select(CaseInsight.id).where(CaseInsight.case_id == resource_id)
                        )
                    ),
                ),
            ]
        if resource_type == "memories":
            return [
                self._memory_generation_task_dep(resource_id),
                self._dep(
                    "memory_evidences",
                    MemoryEvidence.memory_id == resource_id,
                    blocking=False,
                ),
                self._dep("memory_events", MemoryEvent.memory_id == resource_id, blocking=False),
            ]
        raise ValueError(f"Unsupported cleanup resource: {resource_type}")

    def _dep(
        self,
        name: str,
        condition: ColumnElement[bool],
        *,
        blocking: bool = True,
    ) -> CleanupDependency:
        model = {
            "experts": WritingExpert,
            "cases": WritingCase,
            "memories": MemoryItem,
            "generation_tasks": GenerationTask,
            "style_signals": StyleSignal,
            "case_insights": CaseInsight,
            "memory_evidences": MemoryEvidence,
            "memory_events": MemoryEvent,
        }[name]
        count = int(
            self._session.scalar(select(func.count()).select_from(model).where(condition)) or 0
        )
        return CleanupDependency(name=name, count=count, blocking=blocking)

    def _memory_generation_task_dep(self, memory_id: int) -> CleanupDependency:
        count = sum(
            1
            for task in self._session.scalars(select(GenerationTask))
            if self._trace_includes_memory(task.trace, memory_id)
        )
        return CleanupDependency(name="generation_tasks", count=count, blocking=True)

    def _trace_includes_memory(self, trace: object, memory_id: int) -> bool:
        if not isinstance(trace, dict):
            return False
        raw_memory_ids = trace.get("memory_ids", [])
        if not isinstance(raw_memory_ids, list):
            return False
        return any(self._matches_memory_id(item, memory_id) for item in raw_memory_ids)

    def _matches_memory_id(self, item: object, memory_id: int) -> bool:
        if isinstance(item, int):
            return item == memory_id
        if isinstance(item, str) and item.isdigit():
            return int(item) == memory_id
        return False

    def _delete_memory_child_records(self, memory_id: int) -> dict[str, int]:
        evidence_count = int(
            self._session.scalar(
                select(func.count())
                .select_from(MemoryEvidence)
                .where(MemoryEvidence.memory_id == memory_id)
            )
            or 0
        )
        event_count = int(
            self._session.scalar(
                select(func.count())
                .select_from(MemoryEvent)
                .where(MemoryEvent.memory_id == memory_id)
            )
            or 0
        )
        self._session.execute(delete(MemoryEvidence).where(MemoryEvidence.memory_id == memory_id))
        self._session.execute(delete(MemoryEvent).where(MemoryEvent.memory_id == memory_id))
        return {"memory_evidences": evidence_count, "memory_events": event_count}
