from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SearchQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=255)
    max_results: int = Field(default=5, ge=1, le=10)
    persist: bool = True


class SearchResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    query: str
    title: str
    snippet: str
    url: str
    provider: str
    confidence: float
    is_verified: bool
    conflict_status: str
    fetched_at: datetime


class RetrievalIndexRequest(BaseModel):
    source_type: str = Field(min_length=1, max_length=64)
    source_id: int
    title: str = Field(min_length=1, max_length=255)
    text: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)


class RetrievalDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_type: str
    source_id: int
    title: str
    text: str
    tags: list[str]
    content_hash: str
    created_at: datetime


class SimilarDocumentResponse(BaseModel):
    document: RetrievalDocumentResponse
    score: float

