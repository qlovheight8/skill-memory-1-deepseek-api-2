from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings
from app.llm.deepseek import DeepSeekGateway
from app.llm.gateway import LLMGateway


def get_llm_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> LLMGateway:
    return DeepSeekGateway(settings)

