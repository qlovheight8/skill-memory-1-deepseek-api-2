from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.script import Script, ScriptMaterial
from app.schemas.scripts import MaterialCreate, ScriptCreate


class ScriptRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, payload: ScriptCreate) -> Script:
        item = Script(name=payload.name, summary=payload.summary, tags=payload.tags)
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def list_all(self) -> list[Script]:
        return list(self._session.scalars(select(Script).order_by(Script.id)))

    def get(self, script_id: int) -> Script | None:
        return self._session.get(Script, script_id)

    def get_by_name(self, name: str) -> Script | None:
        return self._session.scalar(select(Script).where(Script.name == name))

    def add_material(self, script_id: int, payload: MaterialCreate) -> ScriptMaterial:
        item = ScriptMaterial(script_id=script_id, **payload.model_dump())
        self._session.add(item)
        self._session.commit()
        self._session.refresh(item)
        return item

    def materials(self, script_id: int, spoiler_level: str | None = None) -> list[ScriptMaterial]:
        statement = select(ScriptMaterial).where(ScriptMaterial.script_id == script_id)
        if spoiler_level:
            statement = statement.where(ScriptMaterial.spoiler_level == spoiler_level)
        return list(self._session.scalars(statement.order_by(ScriptMaterial.id)))
