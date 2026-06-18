from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database.models.generation import GenerationTask
from app.database.models.growth import MemoryItem
from app.services.memory_scoring import memory_dimension, memory_quality_score


@dataclass(frozen=True)
class MemorySelection:
    items: list[MemoryItem]
    prompt_memories: list[str]
    memory_plan: dict[str, dict[str, object]]
    memory_dimensions: dict[str, list[int]]
    avoided_recent_strategies: list[str]


class MemorySelectionService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def select(
        self,
        *,
        assistant_id: int,
        expert_id: int | None,
        topic: str,
        content_type: str,
        limit: int = 6,
        character_budget: int = 1800,
    ) -> MemorySelection:
        recent_tasks = self._recent_tasks(assistant_id, expert_id)
        recent_memory_ids = self._recent_memory_ids(recent_tasks)
        candidates = self._candidates(assistant_id, expert_id)
        candidates.sort(
            key=lambda item: self._rank(
                item,
                expert_id=expert_id,
                topic=topic,
                content_type=content_type,
                recent_memory_ids=recent_memory_ids,
            ),
            reverse=True,
        )

        selected: list[MemoryItem] = []
        used_dimensions: set[str] = set()
        for item in candidates:
            dimension = memory_dimension(item.memory_type, item.metadata_json, item.content)
            if dimension in used_dimensions:
                continue
            selected.append(item)
            used_dimensions.add(dimension)
            if len(selected) >= limit:
                break

        prompt_memories: list[str] = []
        final_items: list[MemoryItem] = []
        used_characters = 0
        for item in selected:
            remaining = character_budget - used_characters
            if remaining <= 0:
                break
            content = item.content[:remaining]
            if not content:
                continue
            prompt_memories.append(content)
            final_items.append(item)
            used_characters += len(content)

        memory_plan: dict[str, dict[str, object]] = {}
        memory_dimensions: dict[str, list[int]] = {}
        for item, content in zip(final_items, prompt_memories, strict=True):
            dimension = memory_dimension(item.memory_type, item.metadata_json, item.content)
            memory_dimensions.setdefault(dimension, []).append(item.id)
            memory_plan.setdefault(
                dimension,
                {"memory_id": item.id, "instruction": content},
            )
        return MemorySelection(
            items=final_items,
            prompt_memories=prompt_memories,
            memory_plan=memory_plan,
            memory_dimensions=memory_dimensions,
            avoided_recent_strategies=self._recent_strategy_signatures(recent_tasks),
        )

    def _candidates(self, assistant_id: int, expert_id: int | None) -> list[MemoryItem]:
        statement = select(MemoryItem).where(
            MemoryItem.status == "active",
            MemoryItem.assistant_id == assistant_id,
        )
        if expert_id is not None:
            statement = statement.where(
                or_(MemoryItem.expert_id.is_(None), MemoryItem.expert_id == expert_id)
            )
        else:
            statement = statement.where(MemoryItem.expert_id.is_(None))
        return list(self._session.scalars(statement.order_by(MemoryItem.id.desc()).limit(100)))

    def _rank(
        self,
        item: MemoryItem,
        *,
        expert_id: int | None,
        topic: str,
        content_type: str,
        recent_memory_ids: set[int],
    ) -> tuple[float, float, float, float, int, int]:
        quality, _ = memory_quality_score(
            content=item.content,
            confidence=item.confidence,
            evidence_count=item.evidence_count,
            memory_type=item.memory_type,
            metadata=item.metadata_json,
        )
        expert_score = 1.0 if expert_id is not None and item.expert_id == expert_id else 0.0
        relevance = self._relevance(item, topic, content_type)
        recent_penalty = -0.4 if item.id in recent_memory_ids else 0.0
        return (
            expert_score,
            relevance,
            recent_penalty,
            quality / 100,
            item.evidence_count,
            item.id,
        )

    def _relevance(self, item: MemoryItem, topic: str, content_type: str) -> float:
        haystack = f"{item.memory_type} {item.content} {item.metadata_json}".lower()
        score = 0.3 if content_type.lower() in haystack else 0.0
        for token in self._tokens(topic):
            if token in haystack:
                score += 0.15
        return score

    def _tokens(self, value: str) -> list[str]:
        normalized = value
        for char in ",，。！？!?;；:：\\|_-()（）[]【】":
            normalized = normalized.replace(char, " ")
        return [token.lower() for token in normalized.split() if len(token) >= 2]

    def _recent_tasks(self, assistant_id: int, expert_id: int | None) -> list[GenerationTask]:
        statement = (
            select(GenerationTask)
            .where(GenerationTask.assistant_id == assistant_id)
            .where(GenerationTask.status == "completed")
            .order_by(GenerationTask.id.desc())
            .limit(5)
        )
        if expert_id is not None:
            statement = statement.where(GenerationTask.writing_expert_id == expert_id)
        return list(self._session.scalars(statement))

    def _recent_memory_ids(self, tasks: list[GenerationTask]) -> set[int]:
        result: set[int] = set()
        for task in tasks:
            if not isinstance(task.trace, dict):
                continue
            values = task.trace.get("memory_ids", [])
            if isinstance(values, list):
                result.update(item for item in values if isinstance(item, int))
        return result

    def _recent_strategy_signatures(self, tasks: list[GenerationTask]) -> list[str]:
        signatures: list[str] = []
        for task in tasks:
            if not isinstance(task.trace, dict):
                continue
            plan = task.trace.get("memory_plan")
            if not isinstance(plan, dict):
                continue
            signature = "|".join(
                f"{dimension}:{value.get('memory_id')}"
                for dimension, value in sorted(plan.items())
                if isinstance(value, dict)
            )
            if signature and signature not in signatures:
                signatures.append(signature)
        return signatures
