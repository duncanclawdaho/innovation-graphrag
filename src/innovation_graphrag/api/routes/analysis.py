from fastapi import APIRouter

from innovation_graphrag.api.models import (
    WhitespaceAnalysisRequest,
    WhitespaceAnalysisResponse,
)
from innovation_graphrag.api.services import analyze_whitespace_service

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/whitespace", response_model=WhitespaceAnalysisResponse)
def analyze_whitespace(payload: WhitespaceAnalysisRequest) -> WhitespaceAnalysisResponse:
    return analyze_whitespace_service(payload)
