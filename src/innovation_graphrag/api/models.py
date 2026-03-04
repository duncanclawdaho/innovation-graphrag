from typing import Literal, Any

from pydantic import BaseModel, Field


class LiteratureIngestRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=200)
    max_results: int = Field(default=10, ge=1, le=100)
    source: Literal["openalex", "semanticscholar", "arxiv", "patentsview", "crossref"] = "openalex"


class PriorArtIngestRequest(BaseModel):
    technology_area: str = Field(..., min_length=1, max_length=120)
    assignee: str | None = Field(default=None, max_length=120)
    max_results: int = Field(default=10, ge=1, le=100)


class IngestResponse(BaseModel):
    source_type: str
    status: str
    ingested_count: int


class WhitespaceAnalysisRequest(BaseModel):
    science_momentum: float = Field(..., ge=0.0, le=1.0)
    patent_crowding: float = Field(..., ge=0.0, le=1.0)
    translation_gap: float = Field(..., ge=0.0, le=1.0)
    feasibility: float = Field(..., ge=0.0, le=1.0)
    risk: float = Field(..., ge=0.0, le=1.0)


class WhitespaceAnalysisResponse(BaseModel):
    whitespace_score: float
    priority: str
    metrics: dict[str, float] | None = None

class DraftRequest(BaseModel):
    idea: str = Field(..., min_length=10)
    topic_query: str = Field(default="general")

class DraftResponse(BaseModel):
    draft: dict[str, Any]
    status: str
