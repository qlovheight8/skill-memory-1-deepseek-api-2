from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_web_search_provider
from app.api.security import require_api_key
from app.database.repositories.retrieval import RetrievalRepository
from app.database.session import get_db
from app.schemas.search import (
    RetrievalDocumentResponse,
    RetrievalIndexRequest,
    SearchQueryRequest,
    SearchResultResponse,
    SimilarDocumentResponse,
)
from app.services.retrieval_service import LocalSemanticRetriever
from app.services.search_service import SearchService
from app.tools.web_search import WebSearchProvider

router = APIRouter(prefix="/search", tags=["search"], dependencies=[Depends(require_api_key)])


@router.post("/query", response_model=list[SearchResultResponse])
def search_web(
    payload: SearchQueryRequest,
    db: Annotated[Session, Depends(get_db)],
    search_provider: Annotated[WebSearchProvider, Depends(get_web_search_provider)],
) -> list[SearchResultResponse]:
    service = SearchService(db, search_provider)
    return [
        SearchResultResponse.model_validate(item)
        for item in service.search(payload.query, payload.max_results, payload.persist)
    ]


@router.post("/documents", response_model=RetrievalDocumentResponse)
def index_document(
    payload: RetrievalIndexRequest,
    db: Annotated[Session, Depends(get_db)],
) -> RetrievalDocumentResponse:
    item = RetrievalRepository(db).index_document(**payload.model_dump())
    return RetrievalDocumentResponse.model_validate(item)


@router.get("/similar", response_model=list[SimilarDocumentResponse])
def similar_documents(
    db: Annotated[Session, Depends(get_db)],
    query: Annotated[str, Query(min_length=1)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[SimilarDocumentResponse]:
    retriever = LocalSemanticRetriever(RetrievalRepository(db))
    return [
        SimilarDocumentResponse(
            document=RetrievalDocumentResponse.model_validate(item.document),
            score=item.score,
        )
        for item in retriever.search(query, limit)
    ]
