from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.assistant import WritingAssistant, WritingExpert
from app.schemas.assistants import WritingAssistantCreate, WritingAssistantUpdate
from app.schemas.experts import WritingExpertCreate, WritingExpertUpdate
from app.services.label_normalizer import normalize_expert_type, normalize_platform


class AssistantRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, payload: WritingAssistantCreate) -> WritingAssistant:
        data = payload.model_dump()
        data["metadata_json"] = {
            **data.get("metadata_json", {}),
            "normalized_platform": normalize_platform(data["platform"]),
        }
        item = WritingAssistant(**data)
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
        data = payload.model_dump(exclude_unset=True)
        if "platform" in data:
            data["metadata_json"] = {
                **item.metadata_json,
                **data.get("metadata_json", {}),
                "normalized_platform": normalize_platform(data["platform"]),
            }
        elif "metadata_json" in data:
            data["metadata_json"] = {
                **data["metadata_json"],
                "normalized_platform": normalize_platform(item.platform),
            }
        for key, value in data.items():
            setattr(item, key, value)
        self._session.commit()
        self._session.refresh(item)
        return item


class ExpertRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, payload: WritingExpertCreate) -> WritingExpert:
        data = payload.model_dump()
        data["metadata_json"] = {
            **data.get("metadata_json", {}),
            "normalized_expert_type": normalize_expert_type(data["expert_type"]),
        }
        item = WritingExpert(**data)
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def get(self, expert_id: int) -> WritingExpert | None:
        return self._session.get(WritingExpert, expert_id)

    def get_by_name(self, assistant_id: int, name: str) -> WritingExpert | None:
        statement = select(WritingExpert).where(
            WritingExpert.assistant_id == assistant_id,
            WritingExpert.name == name,
        )
        return self._session.scalar(statement)

    def list_all(
        self,
        *,
        assistant_id: int | None = None,
        status: str | None = None,
    ) -> list[WritingExpert]:
        statement = select(WritingExpert)
        if assistant_id is not None:
            statement = statement.where(WritingExpert.assistant_id == assistant_id)
        if status:
            statement = statement.where(WritingExpert.status == status)
        return list(self._session.scalars(statement.order_by(WritingExpert.id.desc())))

    def update(self, expert_id: int, payload: WritingExpertUpdate) -> WritingExpert | None:
        item = self.get(expert_id)
        if not item:
            return None
        data = payload.model_dump(exclude_unset=True)
        if "expert_type" in data:
            data["metadata_json"] = {
                **item.metadata_json,
                **data.get("metadata_json", {}),
                "normalized_expert_type": normalize_expert_type(data["expert_type"]),
            }
        elif "metadata_json" in data:
            data["metadata_json"] = {
                **data["metadata_json"],
                "normalized_expert_type": normalize_expert_type(item.expert_type),
            }
        for key, value in data.items():
            setattr(item, key, value)
        self._session.commit()
        self._session.refresh(item)
        return item
