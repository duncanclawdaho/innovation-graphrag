# Parser Pipeline Skeleton (v0.1)

This project now includes a deterministic parser pipeline for literature/prior-art ingestion.

## Components

- `ingestion/parsers.py`
  - `DocumentParser` protocol for deterministic parser interfaces.
  - `OpenAlexWorkParser` concrete parser from `OpenAlexWork` to canonical paper payload.
  - `PriorArtPatentParser` concrete parser for minimal patent records.
- `ingestion/models.py`
  - Canonical payload dataclasses aligned with `schemas/canonical_document.schema.json`.
- `ingestion/pipeline.py`
  - `run_parse_pipeline` orchestrates parse + upsert and returns a parse-run provenance event.
- `extraction/provenance.py`
  - Provenance event dataclass aligned with `schemas/provenance_event.schema.json`.
- `storage/adapters.py`
  - `DocumentUpsertAdapter` interface and `InMemoryDocumentStore` upsert adapter.

## Behavior

Each parse run:
1. Parses raw source records into canonical document objects.
2. Upserts each canonical document through a storage adapter.
3. Emits one parse-run provenance event (`ProvenanceEvent`) with source metadata and retrieval timestamp.

## Testing

See `tests/test_parser_pipeline.py` for parser normalization, provenance emission, and upsert replacement behavior.
