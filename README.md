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
- `GET /opportunities/mock?query=battery`

Example:

```bash
curl "http://localhost:8000/health"
curl "http://localhost:8000/opportunities/mock?query=patent"
```
