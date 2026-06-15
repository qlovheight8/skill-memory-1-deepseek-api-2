from sqlalchemy.orm import Session

from app.database.models.generation import ContentFeedback, GeneratedContent, GenerationTask
from app.schemas.feedback import FeedbackCreate


class GenerationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_task(
        self,
        *,
        script_id: int,
        platform: str,
        user_instruction: str | None,
        expert_id: str,
        expert_version: str,
        trace: dict[str, object],
    ) -> GenerationTask:
        task = GenerationTask(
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
