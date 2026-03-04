from fastapi import APIRouter

from innovation_graphrag.api.models import (
    WhitespaceAnalysisRequest,
    WhitespaceAnalysisResponse,
    DraftRequest,
    DraftResponse
)
from innovation_graphrag.api.services import analyze_whitespace_service, draft_provisional_service

router = APIRouter(tags=["analysis"])


@router.post("/analysis/whitespace", response_model=WhitespaceAnalysisResponse)
def analyze_whitespace(payload: WhitespaceAnalysisRequest) -> WhitespaceAnalysisResponse:
    return analyze_whitespace_service(payload)

@router.post("/draft/provisional", response_model=DraftResponse)
def draft_provisional(payload: DraftRequest) -> DraftResponse:
    return draft_provisional_service(payload)
