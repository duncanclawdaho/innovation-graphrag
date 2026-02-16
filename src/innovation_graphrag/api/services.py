from innovation_graphrag.analysis.whitespace import score_whitespace
from innovation_graphrag.api.models import (
    IngestResponse,
    LiteratureIngestRequest,
    PriorArtIngestRequest,
    WhitespaceAnalysisRequest,
    WhitespaceAnalysisResponse,
)
from innovation_graphrag.ingestion.openalex import OpenAlexClient


def ingest_literature_service(payload: LiteratureIngestRequest) -> IngestResponse:
    client = OpenAlexClient()
    filter_expr = f"default.search:{payload.query.strip()}"
    ingested_count = 0

    try:
        for _ in client.iter_works(
            filter_expr=filter_expr,
            per_page=min(payload.max_results, 100),
            max_results=payload.max_results,
            select_fields=[
                "id",
                "display_name",
                "doi",
                "publication_year",
                "cited_by_count",
                "type",
            ],
        ):
            ingested_count += 1
    except Exception:
        return IngestResponse(
            source_type="literature",
            status="partial" if ingested_count > 0 else "failed",
            ingested_count=ingested_count,
        )

    return IngestResponse(
        source_type="literature",
        status="accepted",
        ingested_count=ingested_count,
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
