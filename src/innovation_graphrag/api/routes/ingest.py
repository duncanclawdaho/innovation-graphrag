from fastapi import APIRouter

from innovation_graphrag.api.models import (
    IngestResponse,
    LiteratureIngestRequest,
    PriorArtIngestRequest,
)
from innovation_graphrag.api.services import (
    ingest_literature_service,
    ingest_prior_art_service,
)

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/literature", response_model=IngestResponse)
def ingest_literature(payload: LiteratureIngestRequest) -> IngestResponse:
    return ingest_literature_service(payload)


@router.post("/prior-art", response_model=IngestResponse)
def ingest_prior_art(payload: PriorArtIngestRequest) -> IngestResponse:
    return ingest_prior_art_service(payload)
