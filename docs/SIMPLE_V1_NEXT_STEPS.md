# SIMPLE V1 Next Steps (Prioritized)

## 1) Highest priority: make prior-art ingestion non-stub for V1.1
- Replace static patent records with one real connector (e.g., Lens/USPTO/PatentsView sample pull).
- Keep current deterministic fixture path for tests.

## 2) Persist run metadata more explicitly
- Add `topic_runs.status`, `error_message`, and `input_config` columns.
- Store source query/filter parameters and retrieval counts per source.

## 3) Neo4j model tidy-up
- Add uniqueness constraints/indexes:
  - `Run(id)`
  - `Paper(doc_id)`
  - `Patent(doc_id)`
  - `Topic(name)`
- Optionally model provenance as separate nodes linked to documents/runs.

## 4) Whitespace signal quality improvements
- Current signal derivation is simple and deterministic; next step is calibrated formulas:
  - science momentum from publication trend + citation velocity
  - patent crowding from assignee concentration + filing velocity
  - translation gap from publication/patent temporal lag

## 5) Add one deterministic DB integration test layer
- Keep fast unit tests.
- Add optional integration test profile (docker-required) that:
  - runs one small topic flow
  - asserts Postgres and Neo4j counts > 0
  - verifies key query invariants

## 6) Add run CLI options
- Flags for `--topic`, `--max-literature`, `--run-id`, `--dry-run`.
- Support output path override and no-write mode for quick validation.
