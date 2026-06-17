import re
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.generation import GenerationTask


class DiversityService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def recent_avoidance(
        self,
        *,
        assistant_id: int,
        expert_id: int | None,
        limit: int = 5,
    ) -> dict[str, Any]:
        tasks = self._recent_tasks(assistant_id=assistant_id, expert_id=expert_id, limit=limit)
        fingerprints: list[dict[str, Any]] = []
        for task in tasks:
            if not isinstance(task.trace, dict):
                continue
            fingerprint = task.trace.get("diversity_fingerprint")
            if isinstance(fingerprint, dict):
                fingerprints.append(fingerprint)
        title_patterns = self._top_values(fingerprints, "title_patterns")
        opening_patterns = self._top_values(fingerprints, "opening_pattern")
        structure_signatures = self._top_values(fingerprints, "structure_signature")
        recently_used_memory_ids = self._recent_memory_ids(tasks)
        return {
            "avoid_recent_title_patterns": title_patterns,
            "avoid_recent_opening_patterns": opening_patterns,
            "avoid_recent_structure_signatures": structure_signatures,
            "recently_used_memory_ids": recently_used_memory_ids,
        }

    def fingerprint(self, *, titles: list[str], content: str) -> dict[str, Any]:
        paragraphs = [line.strip() for line in content.splitlines() if line.strip()]
        opening = paragraphs[0] if paragraphs else content[:80]
        return {
            "title_patterns": [self._pattern(title) for title in titles[:5]],
            "opening_pattern": self._pattern(opening),
            "structure_signature": self._structure_signature(paragraphs),
            "key_phrases": self._key_phrases(" ".join(titles + [content])),
        }

    def assistant_diversity_summary(self, assistant_id: int) -> dict[str, Any]:
        tasks = self._recent_tasks(assistant_id=assistant_id, expert_id=None, limit=20)
        fingerprints: list[dict[str, Any]] = []
        for task in tasks:
            if not isinstance(task.trace, dict):
                continue
            fingerprint = task.trace.get("diversity_fingerprint")
            if isinstance(fingerprint, dict):
                fingerprints.append(fingerprint)
        title_patterns = self._flatten_values(fingerprints, "title_patterns")
        openings = self._flatten_values(fingerprints, "opening_pattern")
        structures = self._flatten_values(fingerprints, "structure_signature")
        return {
            "recent_generation_count": len(tasks),
            "repeated_title_patterns": self._repeated(title_patterns),
            "repeated_opening_patterns": self._repeated(openings),
            "common_structure_signatures": Counter(structures).most_common(5),
        }

    def _recent_tasks(
        self,
        *,
        assistant_id: int,
        expert_id: int | None,
        limit: int,
    ) -> list[GenerationTask]:
        statement = (
            select(GenerationTask)
            .where(GenerationTask.assistant_id == assistant_id)
            .where(GenerationTask.status == "completed")
            .order_by(GenerationTask.id.desc())
            .limit(limit)
        )
        if expert_id is not None:
            statement = statement.where(GenerationTask.writing_expert_id == expert_id)
        return list(self._session.scalars(statement))

    def _recent_memory_ids(self, tasks: list[GenerationTask]) -> list[int]:
        result: list[int] = []
        for task in tasks:
            if not isinstance(task.trace, dict):
                continue
            raw_memory_ids = task.trace.get("memory_ids", [])
            if not isinstance(raw_memory_ids, list):
                continue
            for item in raw_memory_ids:
                if isinstance(item, int) and item not in result:
                    result.append(item)
                elif isinstance(item, str) and item.isdigit() and int(item) not in result:
                    result.append(int(item))
        return result

    def _pattern(self, value: str) -> str:
        text = re.sub(r"\d+", "N", value.strip())
        text = re.sub(r"[，。！？、,.!?:：；;（）()\[\]【】《》\"'“”]+", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:36]

    def _structure_signature(self, paragraphs: list[str]) -> str:
        if not paragraphs:
            return "empty"
        lengths = []
        for paragraph in paragraphs[:8]:
            size = len(paragraph)
            if size <= 40:
                lengths.append("S")
            elif size <= 120:
                lengths.append("M")
            else:
                lengths.append("L")
        return "-".join(lengths)

    def _key_phrases(self, value: str) -> list[str]:
        words = re.findall(r"[\u4e00-\u9fff]{2,6}|[A-Za-z][A-Za-z0-9_]{2,}", value)
        ignored = {"这个", "一个", "我们", "他们", "但是", "因为", "所以", "如果", "不是"}
        counter = Counter(word for word in words if word not in ignored)
        return [word for word, _ in counter.most_common(10)]

    def _top_values(self, fingerprints: list[dict[str, Any]], key: str) -> list[str]:
        values = self._flatten_values(fingerprints, key)
        return [value for value, _ in Counter(values).most_common(5)]

    def _flatten_values(self, fingerprints: list[dict[str, Any]], key: str) -> list[str]:
        result: list[str] = []
        for item in fingerprints:
            value = item.get(key)
            if isinstance(value, str) and value:
                result.append(value)
            elif isinstance(value, list):
                result.extend(str(entry) for entry in value if str(entry).strip())
        return result

    def _repeated(self, values: list[str]) -> list[dict[str, object]]:
        return [
            {"pattern": pattern, "count": count}
            for pattern, count in Counter(values).most_common(5)
            if count > 1
        ]
