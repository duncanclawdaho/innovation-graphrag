# SIMPLE V1 Topic Run Report

## Scope
- Date: 2026-02-15
- Topic: **solid-state battery electrolytes**
- Repo path: `/home/aljo/.openclaw/workspace/repos/innovation-graphrag`
- Goal: run simple end-to-end V1 whitespace flow (ingest → parse/provenance → score → Postgres + Neo4j persistence + tests)

## What was run

### 1) Local stack bring-up + health
Commands:
```bash
cp -n .env.example .env || true
docker compose up -d postgres neo4j
bash scripts/check_stack.sh
sleep 20; bash scripts/check_stack.sh
```

Health check result:
- First check: `postgres is not healthy (starting)`
- Second check: all healthy (`postgres`, `neo4j`, SQL check, Cypher check all passed)

### 2) Ingest + parser/provenance run
Added runner:
- `scripts/run_simple_v1_topic.py`
- `src/innovation_graphrag/runs/simple_v1_topic.py`

Command:
```bash
PYTHONPATH=src uv run python scripts/run_simple_v1_topic.py
```

Run result:
- `run_id`: `simple-v1-solid-state-battery-electrolytes-969c76853c`
- Papers ingested from OpenAlex: `12`
- Prior-art patents ingested from deterministic stub: `4`
- Whitespace normalized score: `0.7468318181818181`
- Priority: `high`
- Artifacts: `artifacts/simple-v1-solid-state-battery-electrolytes-969c76853c/run_payload.json`

Provenance emitted:
- 1 parse-run event for OpenAlex
- 1 parse-run event for prior-art stub

### 3) Database loading + inspection evidence

#### Postgres
Row counts:
```text
topic_runs          | 3
canonical_documents | 16
provenance_events   | 6
```

Latest run sample:
```text
run_id: simple-v1-solid-state-battery-electrolytes-969c76853c
topic: solid-state battery electrolytes
created_at: 2026-02-15 21:01:17.900845+00
```

Canonical doc samples include:
- `paper:openalex:w2197550433` — *Inorganic Solid-State Electrolytes for Lithium Batteries...*
- `paper:openalex:w2796963093` — *Review on solid electrolytes for all-solid-state lithium-ion batteries*

#### Neo4j
Node counts by label:
```text
Paper: 12
Patent: 4
Topic: 1
Run: 1
```

Relationship counts by type:
```text
HAS_DOCUMENT: 16
HAS_RUN: 1
```

Sample run query:
```text
run_id: simple-v1-solid-state-battery-electrolytes-969c76853c
updated_at: 2026-02-15T21:01:20.046Z
score_preview: {"signals": {"science_momentum": 1.0, ...}
```

## Tests
Added deterministic tests:
- `tests/test_simple_v1_topic_flow.py`
  - deterministic prior-art records
  - deterministic signal derivation
  - Postgres SQL persistence generation sanity
  - Neo4j Cypher persistence generation sanity

Executed:
```bash
PYTHONPATH=src uv run python -m unittest discover -s tests -v
```

Result:
- `Ran 35 tests in 0.034s`
- `OK`

## What worked
- End-to-end V1 path executed on one concrete topic.
- Canonical payload + provenance generated and persisted.
- Both Postgres and Neo4j populated and queried with concrete evidence.
- Deterministic tests added and passing.

## Issues/fixes during run
- Neo4j score parameter could not be stored as raw Cypher map from JSON; fixed by storing serialized JSON string (`score_json`).
- Cypher variable reuse (`d`) in single script caused redeclaration error; fixed using per-document variables (`d0`, `d1`, ...).
- Initial stack health check failed because services were still starting; re-ran after wait.
