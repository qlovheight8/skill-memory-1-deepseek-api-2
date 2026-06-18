from dataclasses import dataclass
from typing import Any, TypedDict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models.assistant import WritingAssistant, WritingExpert
from app.database.models.generation import ContentFeedback, GeneratedContent, GenerationTask
from app.database.models.growth import MemoryItem, WritingCase
from app.services.diversity_service import DiversityService
from app.services.memory_scoring import memory_dimension


@dataclass(frozen=True)
class MemoryUsage:
    memory_id: int
    use_count: int


class MemoryEffectiveness(TypedDict):
    memory_id: int
    use_count: int
    good_count: int
    bad_count: int
    neutral_count: int
    edited_count: int


class TrainingService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def assistant_summary(self, assistant_id: int) -> dict[str, Any]:
        assistant = self._session.get(WritingAssistant, assistant_id)
        if not assistant:
            raise ValueError(f"Assistant not found: {assistant_id}")

        expert_count = self._count(WritingExpert, WritingExpert.assistant_id == assistant_id)
        case_count = self._count(WritingCase, WritingCase.assistant_id == assistant_id)
        memory_counts = self._memory_counts(assistant_id)
        recent_tasks = self._recent_tasks(assistant_id)
        memory_usage = self._memory_usage(assistant_id)
        effectiveness = self._memory_effectiveness(assistant_id)
        dimension_coverage = self._dimension_coverage(assistant_id)
        readiness_score = self._readiness_score(
            case_count=case_count,
            active_memories=memory_counts.get("active", 0),
            expert_count=expert_count,
            completed_tasks=len(recent_tasks),
        )

        return {
            "assistant_id": assistant.id,
            "assistant_name": assistant.name,
            "platform": assistant.platform,
            "status": assistant.status,
            "readiness_score": readiness_score,
            "training_status": self._training_status(readiness_score),
            "counts": {
                "experts": expert_count,
                "cases": case_count,
                "candidate_memories": memory_counts.get("candidate", 0),
                "active_memories": memory_counts.get("active", 0),
                "disabled_memories": memory_counts.get("disabled", 0),
                "archived_memories": memory_counts.get("archived", 0),
                "deleted_memories": memory_counts.get("deleted", 0),
            },
            "profile": {
                "description": assistant.description,
                "style_profile": assistant.style_profile,
                "target_audience": assistant.target_audience,
                "forbidden_rules": assistant.forbidden_rules,
                "metadata_json": assistant.metadata_json,
            },
            "top_memories": self._top_memories(assistant_id),
            "recent_generations": recent_tasks,
            "memory_usage": [
                {"memory_id": item.memory_id, "use_count": item.use_count}
                for item in memory_usage[:10]
            ],
            "diversity": DiversityService(self._session).assistant_diversity_summary(assistant_id),
            "dimension_coverage": dimension_coverage,
            "memory_effectiveness": effectiveness,
            "low_effect_memories": [
                item["memory_id"]
                for item in effectiveness
                if item["use_count"] >= 2 and item["bad_count"] > item["good_count"]
            ],
            "training_recommendations": self._training_recommendations(
                case_count=case_count,
                active_memory_count=memory_counts.get("active", 0),
                dimension_coverage=dimension_coverage,
                effectiveness=effectiveness,
            ),
        }

    def _count(self, model: type[Any], *conditions: Any) -> int:
        statement = select(func.count()).select_from(model)
        for condition in conditions:
            statement = statement.where(condition)
        return int(self._session.scalar(statement) or 0)

    def _memory_counts(self, assistant_id: int) -> dict[str, int]:
        rows = self._session.execute(
            select(MemoryItem.status, func.count())
            .where(MemoryItem.assistant_id == assistant_id)
            .group_by(MemoryItem.status)
        ).all()
        return {str(status): int(count) for status, count in rows}

    def _top_memories(self, assistant_id: int) -> list[dict[str, Any]]:
        memories = list(
            self._session.scalars(
                select(MemoryItem)
                .where(MemoryItem.assistant_id == assistant_id)
                .where(MemoryItem.status == "active")
                .order_by(
                    MemoryItem.confidence.desc(),
                    MemoryItem.evidence_count.desc(),
                    MemoryItem.id.desc(),
                )
                .limit(8)
            )
        )
        return [
            {
                "id": item.id,
                "expert_id": item.expert_id,
                "scope": item.scope,
                "memory_type": item.memory_type,
                "confidence": item.confidence,
                "evidence_count": item.evidence_count,
                "content": item.content,
                "metadata_json": item.metadata_json,
            }
            for item in memories
        ]

    def _recent_tasks(self, assistant_id: int) -> list[dict[str, Any]]:
        tasks = list(
            self._session.scalars(
                select(GenerationTask)
                .where(GenerationTask.assistant_id == assistant_id)
                .order_by(GenerationTask.id.desc())
                .limit(8)
            )
        )
        return [
            {
                "id": item.id,
                "status": item.status,
                "content_type": item.content_type,
                "writing_expert_id": item.writing_expert_id,
                "memory_ids": self._trace_memory_ids(item.trace),
                "topic": item.trace.get("topic") if isinstance(item.trace, dict) else None,
                "created_at": item.created_at,
            }
            for item in tasks
        ]

    def _memory_usage(self, assistant_id: int) -> list[MemoryUsage]:
        usage: dict[int, int] = {}
        tasks = self._session.scalars(
            select(GenerationTask).where(GenerationTask.assistant_id == assistant_id)
        )
        for task in tasks:
            for memory_id in self._trace_memory_ids(task.trace):
                usage[memory_id] = usage.get(memory_id, 0) + 1
        return [
            MemoryUsage(memory_id=memory_id, use_count=count)
            for memory_id, count in sorted(usage.items(), key=lambda item: (-item[1], item[0]))
        ]

    def _memory_effectiveness(self, assistant_id: int) -> list[MemoryEffectiveness]:
        metrics: dict[int, dict[str, int]] = {}
        tasks = list(
            self._session.scalars(
                select(GenerationTask).where(GenerationTask.assistant_id == assistant_id)
            )
        )
        for task in tasks:
            memory_ids = self._trace_memory_ids(task.trace)
            if not memory_ids:
                continue
            contents = list(
                self._session.scalars(
                    select(GeneratedContent).where(GeneratedContent.task_id == task.id)
                )
            )
            feedback_rows: list[ContentFeedback] = []
            for content in contents:
                feedback_rows.extend(
                    self._session.scalars(
                        select(ContentFeedback).where(
                            ContentFeedback.generated_content_id == content.id
                        )
                    )
                )
            for memory_id in memory_ids:
                item = metrics.setdefault(
                    memory_id,
                    {
                        "use_count": 0,
                        "good_count": 0,
                        "bad_count": 0,
                        "neutral_count": 0,
                        "edited_count": 0,
                    },
                )
                item["use_count"] += 1
                for feedback in feedback_rows:
                    key = f"{feedback.rating}_count"
                    if key in item:
                        item[key] += 1
                    if feedback.edited_content:
                        item["edited_count"] += 1
        result: list[MemoryEffectiveness] = []
        for memory_id, values in sorted(
            metrics.items(),
            key=lambda pair: (-pair[1]["use_count"], pair[0]),
        ):
            result.append(
                MemoryEffectiveness(
                    memory_id=memory_id,
                    use_count=values["use_count"],
                    good_count=values["good_count"],
                    bad_count=values["bad_count"],
                    neutral_count=values["neutral_count"],
                    edited_count=values["edited_count"],
                )
            )
        return result

    def _dimension_coverage(self, assistant_id: int) -> dict[str, int]:
        memories = self._session.scalars(
            select(MemoryItem).where(
                MemoryItem.assistant_id == assistant_id,
                MemoryItem.status == "active",
            )
        )
        result: dict[str, int] = {}
        for memory in memories:
            dimension = memory_dimension(
                memory.memory_type,
                memory.metadata_json,
                memory.content,
            )
            result[dimension] = result.get(dimension, 0) + 1
        return result

    def _training_recommendations(
        self,
        *,
        case_count: int,
        active_memory_count: int,
        dimension_coverage: dict[str, int],
        effectiveness: list[MemoryEffectiveness],
    ) -> list[str]:
        recommendations: list[str] = []
        if case_count < 3:
            recommendations.append("先为每个专家投喂至少 3 篇高质量案例。")
        if active_memory_count == 0:
            recommendations.append("当前没有已启用记忆，请审核并批准可复用规则。")
        required = ("title_pattern", "opening_hook", "body_structure", "tone_style", "cta_style")
        missing = [dimension for dimension in required if not dimension_coverage.get(dimension)]
        if missing:
            recommendations.append(f"训练维度仍有缺口：{', '.join(missing)}。")
        if any(
            item["use_count"] >= 2 and item["bad_count"] > item["good_count"]
            for item in effectiveness
        ):
            recommendations.append("存在低效记忆，建议人工检查并停用或调整。")
        return recommendations

    def _trace_memory_ids(self, trace: object) -> list[int]:
        if not isinstance(trace, dict):
            return []
        raw_memory_ids = trace.get("memory_ids", [])
        if not isinstance(raw_memory_ids, list):
            return []
        result: list[int] = []
        for item in raw_memory_ids:
            if isinstance(item, int):
                result.append(item)
            elif isinstance(item, str) and item.isdigit():
                result.append(int(item))
        return result

    def _readiness_score(
        self,
        *,
        case_count: int,
        active_memories: int,
        expert_count: int,
        completed_tasks: int,
    ) -> int:
        score = 0
        score += min(35, case_count * 7)
        score += min(35, active_memories * 7)
        score += min(15, expert_count * 5)
        score += min(15, completed_tasks * 3)
        return min(score, 100)

    def _training_status(self, readiness_score: int) -> str:
        if readiness_score >= 75:
            return "trained"
        if readiness_score >= 35:
            return "training"
        return "new"
