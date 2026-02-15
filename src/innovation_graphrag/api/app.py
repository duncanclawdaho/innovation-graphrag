from fastapi import FastAPI
from pydantic import BaseModel

from innovation_graphrag.analysis.whitespace import score_whitespace

app = FastAPI(title="Innovation GraphRAG")


class MockOpportunityInput(BaseModel):
    science_momentum: float = 1.4
    patent_crowding: float = 0.6
    translation_gap: float = 0.7
    feasibility: float = 0.4
    risk: float = 0.3


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/opportunities/mock")
def opportunities_mock() -> dict:
    payload = MockOpportunityInput()
    score = score_whitespace(
        payload.science_momentum,
        payload.patent_crowding,
        payload.translation_gap,
        payload.feasibility,
        payload.risk,
    )
    return {"whitespace_score": score, "priority": "high" if score > 1.0 else "medium"}
