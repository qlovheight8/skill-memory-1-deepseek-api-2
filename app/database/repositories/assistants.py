from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.assistant import WritingAssistant
from app.schemas.assistants import WritingAssistantCreate, WritingAssistantUpdate


class AssistantRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, payload: WritingAssistantCreate) -> WritingAssistant:
        item = WritingAssistant(**payload.model_dump())
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def get(self, assistant_id: int) -> WritingAssistant | None:
        return self._session.get(WritingAssistant, assistant_id)

    def get_by_name(self, name: str) -> WritingAssistant | None:
        statement = select(WritingAssistant).where(WritingAssistant.name == name)
        return self._session.scalar(statement)

    def list_all(self, status: str | None = None) -> list[WritingAssistant]:
        statement = select(WritingAssistant)
        if status:
            statement = statement.where(WritingAssistant.status == status)
        return list(self._session.scalars(statement.order_by(WritingAssistant.id.desc())))

    def update(
        self,
        assistant_id: int,
        payload: WritingAssistantUpdate,
    ) -> WritingAssistant | None:
        item = self.get(assistant_id)
        if not item:
            return None
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        self._session.commit()
        self._session.refresh(item)
        return item
