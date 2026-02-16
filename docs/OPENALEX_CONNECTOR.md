# OpenAlex Connector

This project includes a practical OpenAlex ingestion module:

- **Client module:** `src/innovation_graphrag/ingestion/openalex.py`
- **CLI entrypoint:** `innovation-openalex` (or module `innovation_graphrag.api.openalex_cli`)

It uses only Python stdlib HTTP (`urllib`) and does not add new dependencies.

## What it provides

### Typed data model

`OpenAlexWork` (normalized minimal fields):

- `id: str`
- `title: str`
- `doi: str | None`
- `publication_year: int | None`
- `cited_by_count: int`
- `work_type: str | None`

### Typed client functions

`OpenAlexClient` includes:

- `list_works(...) -> OpenAlexWorksPage`
  - Fetches one `/works` page using OpenAlex `filter`, cursor pagination, and optional `select`/`sort`.
- `iter_works(...) -> Iterator[OpenAlexWork]`
  - Walks cursor pagination and yields normalized records.
- `normalize_work(raw_work) -> OpenAlexWork`
  - Converts raw API item to the minimal typed structure above.

## Usage in Python

```python
from innovation_graphrag.ingestion.openalex import OpenAlexClient

client = OpenAlexClient(mailto="you@example.com")

for work in client.iter_works(
    filter_expr="concepts.id:C2778407487",
    per_page=100,
    max_pages=2,
    max_results=150,
):
    print(work.to_dict())
```

## CLI usage

After install (`pip install -e .`), run:

```bash
innovation-openalex \
  --filter "concepts.id:C2778407487" \
  --per-page 100 \
  --max-pages 1 \
  --max-results 10 \
  --mailto "you@example.com"
```

Without install, from repo root:

```bash
PYTHONPATH=src python -m innovation_graphrag.api.openalex_cli --filter "concepts.id:C2778407487"
```

### Output format

By default, output is JSON Lines (one normalized work per line). Use `--pretty` for indented JSON objects.

## API integration

`POST /ingest/literature` now uses `OpenAlexClient` directly.

- Incoming `query` is mapped to the OpenAlex filter expression `default.search:{query}`.
- `max_results` is passed through to connector pagination limits.
- The route keeps a stable response schema (`IngestResponse`) and reports:
  - `status="accepted"` on successful fetch,
  - `status="partial"` if some works were fetched before an error,
  - `status="failed"` if fetch fails before any result.

## Notes

- OpenAlex cursor pagination starts with `cursor="*"`.
- Use OpenAlex filter syntax directly in `--filter` / `filter_expr`.
- `mailto` is optional but recommended by OpenAlex for contact/identification.
- Errors are surfaced as `OpenAlexError` in Python and non-zero exit in CLI.
