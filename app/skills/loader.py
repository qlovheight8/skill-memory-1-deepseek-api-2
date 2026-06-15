from functools import lru_cache
from pathlib import Path

DEFINITIONS_PATH = Path(__file__).parent / "definitions"


@lru_cache
def load_skill(name: str) -> str:
    path = DEFINITIONS_PATH / f"{name}.md"
    if not path.exists():
        raise ValueError(f"Skill not found: {name}")
    return path.read_text(encoding="utf-8")

