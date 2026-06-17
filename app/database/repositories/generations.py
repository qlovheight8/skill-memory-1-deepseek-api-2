from sqlalchemy.orm import Session

from app.database.models.generation import (
    ContentFeedback,
    GeneratedContent,
    GenerationTask,
    StyleSignal,
)
from app.schemas.feedback import FeedbackCreate


class GenerationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_task(
        self,
        *,
        script_id: int | None,
        assistant_id: int | None,
        platform: str,
        user_instruction: str | None,
        expert_id: str,
        expert_version: str,
        trace: dict[str, object],
        writing_expert_id: int | None = None,
        content_type: str = "copywriting",
    ) -> GenerationTask:
        task = GenerationTask(
            assistant_id=assistant_id,
            writing_expert_id=writing_expert_id,
            content_type=content_type,
            script_id=script_id,
            platform=platform,
            user_instruction=user_instruction,
            selected_expert_id=expert_id,
            selected_expert_version=expert_version,
            trace=trace,
        )
        self._session.add(task)
        self._session.commit()
        self._session.refresh(task)
        return task

    def add_content(
        self,
        task_id: int,
        variant_index: int,
        content: str,
        review_status: str,
        review_issues: list[dict[str, object]],
    ) -> GeneratedContent:
        item = GeneratedContent(
            task_id=task_id,
            variant_index=variant_index,
            content=content,
            review_status=review_status,
            review_issues=review_issues,
        )
        self._session.add(item)
        self._session.flush()
        return item

    def complete(self, task: GenerationTask) -> None:
        task.status = "completed"
        self._session.commit()

    def fail(self, task: GenerationTask, message: str) -> None:
        task.status = "failed"
        task.error_message = message
        self._session.commit()

    def get_content(self, content_id: int) -> GeneratedContent | None:
        return self._session.get(GeneratedContent, content_id)

    def add_feedback(self, content_id: int, payload: FeedbackCreate) -> ContentFeedback:
        item = ContentFeedback(generated_content_id=content_id, **payload.model_dump())
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def add_style_signal(
        self,
        *,
        generated_content_id: int,
        assistant_id: int | None,
        expert_id: str,
        expert_version: str,
        rating: str,
        reason_tags: list[str],
        metadata_json: dict[str, object],
        writing_expert_id: int | None = None,
    ) -> StyleSignal:
        signal_type, weight = self._signal_from_rating(rating)
        signal = StyleSignal(
            assistant_id=assistant_id,
            writing_expert_id=writing_expert_id,
            generated_content_id=generated_content_id,
            expert_id=expert_id,
            expert_version=expert_version,
            rating=rating,
            signal_type=signal_type,
            reason_tags=reason_tags,
            weight=weight,
            confidence=0.7 if rating != "neutral" else 0.4,
            metadata_json=metadata_json,
        )
        self._session.add(signal)
        self._session.commit()
        self._session.refresh(signal)
        return signal

    def _signal_from_rating(self, rating: str) -> tuple[str, float]:
        if rating == "good":
            return "positive", 1.0
        if rating == "bad":
            return "negative", -1.0
        return "neutral", 0.0
