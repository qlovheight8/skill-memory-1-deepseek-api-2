from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_llm_gateway, get_web_search_provider
from app.api.security import require_api_key
from app.database.session import get_db
from app.llm.gateway import LLMGateway, LLMProviderError
from app.schemas.generations import GenerationRequest, GenerationResponse
from app.tools.web_search import WebSearchProvider
from app.workflows.copywriting import CopywritingWorkflow

router = APIRouter(
    prefix="/generations",
    tags=["generations"],
    dependencies=[Depends(require_api_key)],
)


@router.post("", response_model=GenerationResponse)
async def generate_copywriting(
    payload: GenerationRequest,
    db: Annotated[Session, Depends(get_db)],
    llm: Annotated[LLMGateway, Depends(get_llm_gateway)],
    search_provider: Annotated[WebSearchProvider, Depends(get_web_search_provider)],
) -> GenerationResponse:
    try:
        return await CopywritingWorkflow(db, llm, search_provider).run(payload)
    except ValueError as exc:
        if "not active" in str(exc):
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
