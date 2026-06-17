import json

from sqlalchemy.orm import Session

from app.database.session import get_engine
from app.services.default_workspace import bootstrap_default_workspace


def main() -> None:
    with Session(get_engine()) as session:
        result = bootstrap_default_workspace(session)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
