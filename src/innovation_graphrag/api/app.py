from fastapi import FastAPI

from innovation_graphrag.api.models import WhitespaceAnalysisRequest
from innovation_graphrag.api.routes.analysis import router as analysis_router
from innovation_graphrag.api.routes.ingest import router as ingest_router
from innovation_graphrag.api.services import analyze_whitespace_service

app = FastAPI(title="Innovation GraphRAG")

app.include_router(ingest_router)
app.include_router(analysis_router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/opportunities/mock")
def opportunities_mock() -> dict:
    payload = WhitespaceAnalysisRequest(
        science_momentum=1.0,
        patent_crowding=0.2,
        translation_gap=0.8,
        feasibility=0.7,
        risk=0.3,
    )
    result = analyze_whitespace_service(payload)
    return result.model_dump()
