from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings
from app.llm.deepseek import DeepSeekGateway
from app.llm.gateway import LLMGateway
from app.services.search_service import get_search_provider
from app.tools.web_search import WebSearchProvider


def get_llm_gateway(settings: Annotated[Settings, Depends(get_settings)]) -> LLMGateway:
    return DeepSeekGateway(settings)


def get_web_search_provider(
    settings: Annotated[Settings, Depends(get_settings)],
) -> WebSearchProvider:
    return get_search_provider(settings)
