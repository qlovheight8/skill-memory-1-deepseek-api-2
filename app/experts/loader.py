from functools import lru_cache
from pathlib import Path

import yaml

from app.experts.schema import ExpertDefinition

DEFINITIONS_PATH = Path(__file__).parent / "definitions"


@lru_cache
def load_experts() -> dict[str, ExpertDefinition]:
    experts: dict[str, ExpertDefinition] = {}
    for path in sorted(DEFINITIONS_PATH.glob("*.yaml")):
        expert = ExpertDefinition.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        if expert.status == "active":
            experts[expert.id] = expert
    return experts

