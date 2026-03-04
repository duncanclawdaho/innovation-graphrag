# Innovation GraphRAG

Minimal bootstrap implementation for ingestion, extraction, retrieval, and analysis, plus a FastAPI service.

## Project layout
- `src/innovation_graphrag/ingestion` – source ingestion + OpenAlex connector (`docs/OPENALEX_CONNECTOR.md`)
- `src/innovation_graphrag/extraction` – structured fact extraction + provenance objects
- `src/innovation_graphrag/storage` – simple upsert adapters for canonical docs
- `src/innovation_graphrag/retrieval` – hybrid retrieval stub
- `src/innovation_graphrag/analysis` – whitespace scoring logic
- `src/innovation_graphrag/api/app.py` – FastAPI app

Parser pipeline notes: `docs/PARSER_PIPELINE.md`

## Run locally (Python)

```bash
cd /home/aljo/.openclaw/workspace/repos/innovation-graphrag
python3 -m venv .venv
source .venv/bin/activate
make install
make run
```

## Run locally (Docker Compose unified stack)

```bash
cd /home/aljo/.openclaw/workspace/repos/innovation-graphrag
cp .env.example .env
docker compose up -d --build
bash scripts/check_stack.sh
```

This starts `postgres`, `neo4j`, and `api` in one compose network.

- API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Postgres: `localhost:5432`
- Neo4j: `http://localhost:7474`

See `docs/LOCAL_STACK.md` for troubleshooting and optional Qdrant profile.

Run tests:

```bash
cd /home/aljo/.openclaw/workspace/repos/innovation-graphrag
make test
# or directly:
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Quality artifacts:
- `docs/TEST_MATRIX.md`
- `docs/TEST_GAP_REPORT.md`

API docs: `http://localhost:8000/docs`

`POST /ingest/literature` is backed by the real OpenAlex connector (see `docs/OPENALEX_CONNECTOR.md`).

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
