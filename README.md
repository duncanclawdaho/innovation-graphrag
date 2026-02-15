# Innovation GraphRAG

Minimal bootstrap implementation for ingestion, extraction, retrieval, and analysis, plus a FastAPI service.

## Project layout
- `src/innovation_graphrag/ingestion` – source ingestion + OpenAlex connector (`docs/OPENALEX_CONNECTOR.md`)
- `src/innovation_graphrag/extraction` – structured fact extraction stub
- `src/innovation_graphrag/retrieval` – hybrid retrieval stub
- `src/innovation_graphrag/analysis` – whitespace scoring logic
- `src/innovation_graphrag/api/app.py` – FastAPI app

## Run locally

```bash
cd /home/aljo/.openclaw/workspace/repos/innovation-graphrag
python3 -m venv .venv
source .venv/bin/activate
make install
make run
```

Run tests:

```bash
cd /home/aljo/.openclaw/workspace/repos/innovation-graphrag
make test
# or directly:
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

API docs: `http://localhost:8000/docs`

## Endpoints
- `GET /health`
- `GET /opportunities/mock`
- `POST /ingest/literature`
- `POST /ingest/prior-art`
- `POST /analysis/whitespace`

Example:

```bash
curl "http://localhost:8000/health"
curl "http://localhost:8000/opportunities/mock"

curl -X POST "http://localhost:8000/ingest/literature" \
  -H "Content-Type: application/json" \
  -d '{"query":"solid-state battery","max_results":5}'

curl -X POST "http://localhost:8000/ingest/prior-art" \
  -H "Content-Type: application/json" \
  -d '{"technology_area":"battery","assignee":"Acme","max_results":3}'

curl -X POST "http://localhost:8000/analysis/whitespace" \
  -H "Content-Type: application/json" \
  -d '{"science_momentum":0.7,"patent_crowding":0.2,"translation_gap":0.6,"feasibility":0.5,"risk":0.2}'
```
