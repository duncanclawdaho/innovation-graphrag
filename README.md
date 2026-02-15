# Innovation GraphRAG

Minimal bootstrap implementation with modular pipeline components and a FastAPI app.

## Included
- `src/ingestion` – mock document loading
- `src/extraction` – mock entity extraction
- `src/retrieval` – simple keyword retrieval
- `src/analysis` – mock opportunity generation
- `src/app.py` – FastAPI app with health and mock opportunities endpoints

## Quickstart

```bash
cd /home/aljo/.openclaw/workspace/repos/innovation-graphrag
python -m venv .venv
source .venv/bin/activate
make install
make run
```

API will be available at `http://localhost:8000`.

## Endpoints
- `GET /health`
- `GET /opportunities/mock?query=paper`

Example:

```bash
curl 'http://localhost:8000/opportunities/mock?query=paper'
```
