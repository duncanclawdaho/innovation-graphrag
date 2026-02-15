from innovation_graphrag.analysis.whitespace import score_whitespace
from innovation_graphrag.api.models import (
    IngestResponse,
    LiteratureIngestRequest,
    PriorArtIngestRequest,
    WhitespaceAnalysisRequest,
    WhitespaceAnalysisResponse,
)


def ingest_literature_service(payload: LiteratureIngestRequest) -> IngestResponse:
    return IngestResponse(
        source_type="literature",
        status="accepted",
        ingested_count=payload.max_results,
    )


def ingest_prior_art_service(payload: PriorArtIngestRequest) -> IngestResponse:
    return IngestResponse(
        source_type="prior-art",
        status="accepted",
        ingested_count=payload.max_results,
    )


def analyze_whitespace_service(payload: WhitespaceAnalysisRequest) -> WhitespaceAnalysisResponse:
    score = score_whitespace(
        payload.science_momentum,
        payload.patent_crowding,
        payload.translation_gap,
        payload.feasibility,
        payload.risk,
    )
    priority = "high" if score >= 0.6 else "medium" if score >= 0.3 else "low"
    return WhitespaceAnalysisResponse(whitespace_score=score, priority=priority)
