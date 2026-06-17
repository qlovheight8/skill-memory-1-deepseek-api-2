import re
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.growth import MemoryItem


@dataclass(frozen=True)
class GovernanceWarning:
    memory_id: int
    severity: str
    reason: str


class MemoryGovernanceService:
    dimension_keywords = {
        "title_pattern": ["title", "标题", "题目", "钩子", "爆点"],
        "opening_hook": ["opening", "开头", "开场", "前三秒", "第一句"],
        "structure": ["structure", "结构", "段落", "递进", "转折"],
        "tone": ["tone", "语气", "情绪", "氛围", "克制", "夸张"],
        "cta": ["cta", "结尾", "评论", "互动", "转化", "引导"],
        "risk": ["risk", "禁忌", "避免", "不要", "不能", "剧透", "事实"],
    }
    conflict_pairs = [
        (["短", "精简", "克制", "少"], ["长", "详细", "铺陈", "展开"]),
        (["夸张", "强冲突", "标题党", "爆点"], ["克制", "真实", "稳", "不过度"]),
        (["剧透", "真相", "结局", "凶手"], ["不剧透", "避免剧透", "隐藏真相"]),
        (["八卦", "传闻", "爆料"], ["事实", "来源", "核实", "公开资料"]),
    ]

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_items(
        self,
        *,
        status: str | None = None,
        assistant_id: int | None = None,
        expert_id: int | None = None,
    ) -> list[dict[str, Any]]:
        statement = select(MemoryItem)
        if status:
            statement = statement.where(MemoryItem.status == status)
        if assistant_id is not None:
            statement = statement.where(MemoryItem.assistant_id == assistant_id)
        if expert_id is not None:
            statement = statement.where(MemoryItem.expert_id == expert_id)
        memories = list(self._session.scalars(statement.order_by(MemoryItem.id.desc())))
        return [self.analyze(item) for item in memories]

    def analyze(self, memory: MemoryItem) -> dict[str, Any]:
        comparable = self._comparable_memories(memory)
        duplicate_warnings = self._duplicate_warnings(memory, comparable)
        conflict_warnings = self._conflict_warnings(memory, comparable)
        quality_score, quality_notes = self._quality(memory)
        suggested_action = self._suggested_action(
            memory,
            quality_score=quality_score,
            duplicate_warnings=duplicate_warnings,
            conflict_warnings=conflict_warnings,
        )
        return {
            "id": memory.id,
            "assistant_id": memory.assistant_id,
            "expert_id": memory.expert_id,
            "memory_type": memory.memory_type,
            "scope": memory.scope,
            "content": memory.content,
            "status": memory.status,
            "confidence": memory.confidence,
            "evidence_count": memory.evidence_count,
            "metadata_json": memory.metadata_json,
            "quality_score": quality_score,
            "quality_notes": quality_notes,
            "duplicate_warnings": [warning.__dict__ for warning in duplicate_warnings],
            "conflict_warnings": [warning.__dict__ for warning in conflict_warnings],
            "impact_preview": self._impact_preview(memory),
            "suggested_action": suggested_action,
            "created_at": memory.created_at,
            "updated_at": memory.updated_at,
        }

    def _quality(self, memory: MemoryItem) -> tuple[int, list[str]]:
        score = 20
        notes: list[str] = []
        content = memory.content.strip()
        if len(content) >= 24:
            score += 15
        else:
            notes.append("内容偏短，建议补成可执行规则。")
        if len(content) >= 80:
            score += 10
        if memory.evidence_count >= 2:
            score += 15
        else:
            notes.append("证据数较少，批准前建议人工确认。")
        if memory.confidence >= 0.6:
            score += 10
        dimensions = self._dimensions(memory)
        if dimensions:
            score += min(20, len(dimensions) * 5)
        else:
            notes.append("缺少标题、开头、结构、语气、结尾或禁忌等明确维度。")
        if self._has_action_signal(content):
            score += 10
        else:
            notes.append("表达较泛，建议改成“应该如何写/避免什么”。")
        if self._has_generic_signal(content):
            score -= 10
            notes.append("存在泛化倾向，容易让文风变窄或变同质。")
        return max(0, min(100, score)), notes

    def _duplicate_warnings(
        self,
        memory: MemoryItem,
        comparable: list[MemoryItem],
    ) -> list[GovernanceWarning]:
        warnings: list[GovernanceWarning] = []
        memory_tokens = set(self._tokens(memory.content))
        for other in comparable:
            if not memory_tokens:
                continue
            other_tokens = set(self._tokens(other.content))
            overlap = len(memory_tokens & other_tokens) / max(1, len(memory_tokens | other_tokens))
            if memory.content.strip() == other.content.strip():
                warnings.append(
                    GovernanceWarning(other.id, "high", "与另一条记忆内容完全相同，建议合并。")
                )
            elif overlap >= 0.58:
                warnings.append(
                    GovernanceWarning(other.id, "medium", "与另一条记忆语义接近，建议审批前比对。")
                )
        return warnings

    def _conflict_warnings(
        self,
        memory: MemoryItem,
        comparable: list[MemoryItem],
    ) -> list[GovernanceWarning]:
        warnings: list[GovernanceWarning] = []
        text = memory.content.lower()
        for other in comparable:
            other_text = other.content.lower()
            for left, right in self.conflict_pairs:
                if self._contains_any(text, left) and self._contains_any(other_text, right):
                    warnings.append(
                        GovernanceWarning(other.id, "medium", "可能与另一条记忆方向冲突。")
                    )
                    break
                if self._contains_any(text, right) and self._contains_any(other_text, left):
                    warnings.append(
                        GovernanceWarning(other.id, "medium", "可能与另一条记忆方向冲突。")
                    )
                    break
        return warnings

    def _comparable_memories(self, memory: MemoryItem) -> list[MemoryItem]:
        statement = select(MemoryItem).where(
            MemoryItem.id != memory.id,
            MemoryItem.status != "deleted",
            MemoryItem.assistant_id == memory.assistant_id,
            MemoryItem.scope == memory.scope,
        )
        if memory.expert_id is None:
            statement = statement.where(MemoryItem.expert_id.is_(None))
        else:
            statement = statement.where(MemoryItem.expert_id == memory.expert_id)
        return list(self._session.scalars(statement.order_by(MemoryItem.id.desc()).limit(50)))

    def _dimensions(self, memory: MemoryItem) -> list[str]:
        text = f"{memory.memory_type} {memory.content} {memory.metadata_json}".lower()
        return [
            dimension
            for dimension, keywords in self.dimension_keywords.items()
            if self._contains_any(text, keywords)
        ]

    def _impact_preview(self, memory: MemoryItem) -> str:
        scope = "当前助手所有专家" if memory.scope == "assistant" else "当前专家"
        if memory.scope == "global":
            scope = "全局生成"
        return f"批准后会作为{scope}的长期写作规则参与生成：{memory.content[:120]}"

    def _suggested_action(
        self,
        memory: MemoryItem,
        *,
        quality_score: int,
        duplicate_warnings: list[GovernanceWarning],
        conflict_warnings: list[GovernanceWarning],
    ) -> str:
        if any(item.severity == "high" for item in duplicate_warnings):
            return "merge"
        if conflict_warnings:
            return "review_conflict"
        if quality_score < 55:
            return "edit_before_approve"
        if memory.status == "candidate":
            return "approve_after_review"
        return "monitor"

    def _tokens(self, value: str) -> list[str]:
        normalized = re.sub(r"[^\w\u4e00-\u9fff]+", " ", value.lower())
        parts = [item for item in normalized.split() if len(item) >= 2]
        chinese_windows = re.findall(r"[\u4e00-\u9fff]{2,6}", value)
        chinese_text = "".join(re.findall(r"[\u4e00-\u9fff]+", value))
        bigrams = [
            chinese_text[index : index + 2]
            for index in range(max(0, len(chinese_text) - 1))
        ]
        return parts + chinese_windows + bigrams

    def _contains_any(self, text: str, keywords: list[str]) -> bool:
        return any(keyword.lower() in text for keyword in keywords)

    def _has_action_signal(self, value: str) -> bool:
        return self._contains_any(
            value.lower(),
            ["应该", "优先", "避免", "不要", "先", "再", "最后", "使用", "突出", "控制"],
        )

    def _has_generic_signal(self, value: str) -> bool:
        return self._contains_any(value.lower(), ["更短", "更克制", "更好", "更自然", "用户倾向"])
