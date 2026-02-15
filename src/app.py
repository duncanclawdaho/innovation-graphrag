from fastapi import FastAPI

from analysis import generate_mock_opportunities
from extraction import extract_entities
from ingestion import load_documents
from retrieval import retrieve_context

app = FastAPI(title="Innovation GraphRAG API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/opportunities/mock")
def opportunities_mock(query: str = "paper") -> dict[str, object]:
    docs = load_documents()
    entities = extract_entities(docs)
    context = retrieve_context(query=query, entities=entities)
    opportunities = generate_mock_opportunities(context)
    return {"query": query, "count": len(opportunities), "items": opportunities}
