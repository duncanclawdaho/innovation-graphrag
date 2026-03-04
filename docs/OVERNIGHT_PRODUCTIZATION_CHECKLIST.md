# Overnight Productization Checklist (Minimal Complexity Creep)

## Scope and intent
This checklist is based on the current repo state (working simple v1 pipeline, mocked API ingestion services, optional docker stack, and mostly unit-level tests). The goal is **reliable daily runs** first, not dense architecture expansion.

---

## Architecture simplification for reliable daily runs

### Do now (this week)
1. **Pick one execution path as “official” for daily runs**
   - Use `scripts/run_simple_v1_topic.py` + docker compose stack as the single supported path.
   - Rationale: today there are multiple paths (`src/app.py` legacy, FastAPI routes, direct run script), which increases operator confusion.

2. **Remove/retire legacy duplicate app surface (`src/app.py` + top-level stub packages)**
   - Keep only `innovation_graphrag.api.app` as API entrypoint.
   - Rationale: duplicate app modules create drift and break contract confidence.

3. **Externalize hardcoded credentials/hosts in `simple_v1_topic.py`**
   - Replace fixed `innovation_dev_password`, `neo4j_dev_password`, host assumptions with env reads (already present in compose).
   - Rationale: hardcoded values are the fastest path to brittle runs.

4. **Add one orchestration command for daily run**
   - Example: `python -m innovation_graphrag.runs.simple_v1_topic --topic ... --max-literature ...`.
   - Rationale: script-only execution works, but productization needs one stable CLI contract.

5. **Add a run status manifest artifact**
   - Save `artifacts/<run_id>/manifest.json` with start/end time, counts, db write status, score, and errors.
   - Rationale: makes failures debuggable without deep logs.

6. **Define idempotency behavior**
   - If `run_id` is provided, rerun should upsert safely and not duplicate provenance rows unexpectedly.
   - Rationale: daily jobs must tolerate retries.

### Do later (after daily stability)
1. Postgres migration tooling (Alembic or SQL migration folder).
2. Replace subprocess/docker-exec SQL calls with direct DB drivers.
3. Optional Qdrant integration path hardening.

### Avoid (for now)
1. Full bronze/silver/gold refactor.
2. Multi-source connectors beyond OpenAlex + one prior-art source.
3. Probabilistic entity resolution/review queues.
4. Complex async workflow engine.

**Why avoid now:** these are valuable, but they increase moving parts before the basic daily job loop is hardened.

---

## Release gates (quality / cost / latency)

## Do now (enforce before tagging a release)

### Quality gates
- **Q1: Test pass rate = 100% in clean env**
  - Must pass all unit + API contract tests with dependencies installed.
- **Q2: Daily run contract test passes**
  - One integration test executes topic flow against compose and verifies:
  - `topic_runs >= 1`, `canonical_documents > 0`, Neo4j run node exists, artifact written.
- **Q3: API contract stability**
  - `/health`, `/ingest/*`, `/analysis/whitespace` response schemas unchanged unless versioned.

### Cost gates
- **C1: Per-run source cap**
  - `max_literature <= 25` default; no unbounded fetch.
- **C2: Infra budget visibility**
  - Persist run-level record: docs fetched, API calls made, runtime seconds.
- **C3: No hidden premium dependencies**
  - Release cannot require paid/vector infra by default path.

### Latency gates
- **L1: `/health` p95 < 300ms local compose**
- **L2: `/analysis/whitespace` p95 < 200ms**
- **L3: Daily run wall-clock (default topic) < 5 minutes**

## Do later
- Retrieval quality gates (Recall@k/nDCG) when retrieval is non-stub.
- Calibration gates (Brier/ECE) when labeled data exists.

## Avoid
- Premature SLO expansion to dozens of metrics.
- CI gate explosion that slows iteration without protecting production risk.

---

## Minimal daily-run operating checklist

### Do now
1. `docker compose up -d --build`
2. `bash scripts/check_stack.sh`
3. Run topic flow command/script
4. Verify artifact manifest + DB writes
5. Record pass/fail in simple run log (`artifacts/daily_runs.jsonl`)

### Do later
- Add scheduled trigger + alerting.

### Avoid
- Building full monitoring stack before run reliability is proven.

---

## Summary decision policy
- **Default to boring, deterministic, and observable.**
- Add complexity only when a current reliability/quality/cost issue cannot be solved with simpler controls.
