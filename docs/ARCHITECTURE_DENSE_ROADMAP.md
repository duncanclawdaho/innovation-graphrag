# Innovation-GraphRAG Dense Architecture Roadmap

## 1) Purpose
This document upgrades the current **simple v1** implementation into a dense, implementation-ready, multi-source intelligence pipeline while staying compatible with the existing Docker Compose stack:
- `postgres`
- `neo4j`
- `api`
- optional `qdrant` profile

It is intentionally pragmatic: each phase includes concrete deliverables, risks, and migration steps from the current repo state.

---

## 2) Current State (as of repo snapshot)

### What exists now
- Ingestion: parser + parse pipeline (`ingestion/pipeline.py`) with OpenAlex connector.
- Extraction: stub fact extraction (`extraction/pipeline.py`).
- Storage: in-memory upsert adapter only (`storage/adapters.py`).
- Retrieval: hybrid retrieval stub (`retrieval/hybrid.py`).
- Analysis: whitespace scoring function and API endpoints.
- API services currently return accepted/mocked responses for ingestion.

### Gaps to close
- No persistent ingestion ledger or document lifecycle.
- No dedup/entity resolution.
- No provenance persisted in queryable form.
- No real ranking/reranking orchestration.
- No calibration loop for whitespace/opportunity score.
- No cost controls (token/model/budget) and no release evaluation gates.

---

## 3) Target Dense Architecture (compatible with current stack)

## 3.1 Logical pipeline
1. **Source ingestion adapters** (OpenAlex, Crossref, patents, market/news feeds).
2. **Normalization + canonicalization** into unified document schema.
3. **Dedup + entity resolution** (document-level + entity-level).
4. **Provenance capture** for every transform and derived artifact.
5. **Graph modeling + persistence** (Neo4j) and relational persistence (Postgres).
6. **Hybrid retrieval orchestration** (lexical + vector + graph).
7. **Ranking + calibration** (blended score + calibrated opportunity score).
8. **Evaluation gates + monitoring** to control quality and spend.

## 3.2 Storage responsibilities
- **Postgres (system of record)**
  - Raw ingest ledger
  - Canonical documents
  - Dedup clusters / entity registry
  - Feature store for ranking/calibration
  - Evaluation results and cost telemetry
- **Neo4j (relationship intelligence)**
  - Entities (`Paper`, `Patent`, `Org`, `Author`, `Concept`, `Technology`)
  - Relations (`CITES`, `ASSIGNS_TO`, `MENTIONS`, `SAME_AS`, `DERIVED_FROM`)
  - Provenance-linked edges and graph traversal workload
- **Qdrant (optional profile)**
  - Dense vectors for semantic retrieval and rerank candidates
  - If disabled: degraded mode via lexical+graph only

## 3.3 Data lifecycle layers
- **Bronze**: raw source payloads + source metadata + checksum
- **Silver**: normalized canonical docs + parsed fields
- **Gold**: resolved entities/claims/opportunities + scored/retrievable units

---

## 4) Implementation Blueprint by Capability

## 4.1 Ingestion (multi-source)
**Implement**
- `ingestion/connectors/` with connector interface:
  - `fetch(since, cursor) -> list[RawRecord], next_cursor`
  - built-in: OpenAlex (existing), Crossref (new), patents (new adapter skeleton)
- `ingestion/jobs.py` for batch ingestion orchestration and retries.
- `storage/postgres_ingest.py` for persistence of raw records and run metadata.

**Postgres tables (minimum)**
- `ingest_runs(run_id, source, started_at, ended_at, status, cursor, error)`
- `raw_records(raw_id, run_id, source, source_id, payload_json, payload_hash, seen_at)`
- `canonical_documents(doc_id, source, title, abstract, pub_date, identifiers_json, language, text_hash, updated_at)`

## 4.2 Dedup + Entity Resolution
**Document dedup**
- Stage A deterministic keys: DOI, PMID, patent number, normalized title+year hash.
- Stage B fuzzy similarity: title trigram + author overlap + publication year window.
- Stage C cluster assignment with confidence (`dedup_cluster_id`, `match_score`).

**Entity resolution**
- Registry tables for `org`, `author`, `concept`, `technology` canonical IDs.
- Alias table + confidence + evidence pointers.
- Resolution policy:
  - hard-link if deterministic identifier match
  - soft-link threshold (e.g. >=0.88) else queue for review.

**Outputs**
- `document_links` (`duplicate_of`, `version_of`, `preprint_of`)
- `entity_aliases`
- Neo4j `SAME_AS` edges with confidence/property provenance.

## 4.3 Provenance (first-class)
Persist provenance for every operation:
- source record origin
- parser/version used
- model/version used for extraction
- prompt/config hash
- timestamp + run id

**Provenance model**
- `provenance_events(event_id, run_id, activity_type, actor, tool_version, config_hash, at)`
- `provenance_links(event_id, input_ref, output_ref, link_type)`
- Neo4j `(:Artifact)-[:DERIVED_FROM {event_id}] -> (:Artifact)`

This allows auditability and reproducibility from any opportunity back to source rows.

## 4.4 Graph modeling
**Core labels**
- `Document`, `Paper`, `Patent`, `Organization`, `Author`, `Concept`, `Claim`, `Opportunity`

**Core relations**
- `CITES`, `AUTHORED_BY`, `ASSIGNED_TO`, `MENTIONS`, `SUPPORTS`, `CONTRADICTS`, `DERIVED_FROM`, `SAME_AS`, `TARGETS_TECH`

**Operational rule**
- Upsert keys must be deterministic and immutable (e.g., `org_canonical_id`, `doc_id`).
- Attach `confidence`, `evidence_count`, `last_seen_at` to edges where appropriate.

## 4.5 Retrieval + ranking
**Candidate generation**
- Lexical: Postgres FTS BM25-like ranking over canonical docs.
- Vector: Qdrant ANN (optional profile).
- Graph: Neo4j expansion from query entities/concepts.

**Fusion + rerank**
- Reciprocal rank fusion (RRF) for lexical/vector/graph candidates.
- Feature reranker (`retrieval/rerank.py`) with features:
  - relevance (`lexical_score`, `semantic_score`, `graph_score`)
  - novelty (`citation_gap`, `patent_density_inverse`)
  - credibility (`source_quality`, `evidence_count`)
  - recency (`time_decay`)
- Output top-k with explanation payload.

## 4.6 Scoring calibration
Current whitespace score remains, but add calibration pipeline:
- `analysis/features.py` to compute feature vectors from corpus slices.
- `analysis/calibration.py` for isotonic/logistic calibration (start logistic).
- `analysis/thresholds.yaml` to externalize operating points by use case.

**Calibration data**
- Human-labeled opportunity outcomes (pilot set)
- Backtesting labels from historical known successes/failures

**Quality target**
- Brier score and calibration error tracked per release gate.

## 4.7 Cost controls
- Per-run budget config (`max_tokens`, `max_docs`, `max_model_calls`, `max_wall_time`).
- Model tiering policy:
  - Tier-0 heuristics/rules
  - Tier-1 small model for extraction triage
  - Tier-2 expensive model only for shortlisted candidates
- Cache keys by `(model, prompt_hash, input_hash)`.
- Stop conditions on marginal utility (if N new docs produce <X gain, terminate run).

## 4.8 Evaluation gates
Create CI+runtime gates before promotion:
- **Data gate**: schema conformity, null-rate bounds, dedup precision floor.
- **Retrieval gate**: Recall@k, nDCG@k, MRR thresholds.
- **Scoring gate**: calibration error / Brier / PR-AUC minima.
- **Cost gate**: cost/query and latency budget.
- **Regression gate**: no >Y% drop vs baseline on evaluation suite.

Artifacts written to `artifacts/evals/<run_id>/` and summarized in docs.

---

## 5) Phased Roadmap

## V1.1 (Dense Foundations) — 2 to 3 weeks
### Deliverables
1. Persistent ingestion ledger in Postgres (`ingest_runs`, `raw_records`, `canonical_documents`).
2. Replace in-memory adapter with Postgres adapter + tests.
3. Dedup v1 (deterministic + fuzzy score) and duplicate cluster table.
4. Provenance persistence for parser/extraction events.
5. Neo4j upsert service for `Document`, `Concept`, basic relations.
6. Retrieval implementation v1: lexical + graph fusion (Qdrant optional off).
7. Initial evaluation harness:
   - retrieval smoke benchmark
   - dedup precision spot-check
   - ingestion data quality checks

### Risks
- Schema churn while features are being added.
- Inconsistent doc IDs between stores.
- Graph write throughput bottlenecks.

### Mitigations
- Introduce migration scripts and immutable ID policy early.
- Dual-write verification tests (Postgres vs Neo4j key parity).
- Batch upserts and idempotency keys.

## V1.2 (Intelligence Quality + Cost Discipline) — 3 to 5 weeks
### Deliverables
1. Entity resolution registry (`org/author/concept`) + alias/confidence model.
2. Qdrant integration profile for semantic retrieval + fallback mode tests.
3. Feature-based reranker with explainability payload.
4. Scoring calibration pipeline and thresholds config.
5. Budget manager middleware with per-request and per-batch guards.
6. Evaluation gate automation in CI (retrieval/scoring/cost).
7. Observability metrics:
   - ingest throughput
   - dedup hit ratio
   - retrieval latency
   - cost per successful opportunity candidate

### Risks
- Calibration set too small/biased.
- Vector quality drift from embedding version changes.
- Costs rise unexpectedly with richer prompts.

### Mitigations
- Start with strict canary set and confidence intervals.
- Embed version pinning + reindex policy.
- Enforce tiered model routing and hard token ceilings.

## V2 (Adaptive Multi-source Intelligence) — 6 to 10 weeks
### Deliverables
1. Multi-source ingestion at scale (literature + patents + market + standards/news).
2. Claim graph and contradiction/support reasoning over evidence sets.
3. Opportunity objects with temporal trend decomposition and uncertainty.
4. Active-learning loop (human review feeds calibration + entity resolution).
5. Policy-driven query planner choosing lexical/vector/graph weights by query intent.
6. Near-real-time incremental updates with freshness SLAs.

### Risks
- Source licensing / compliance complexity.
- Human review bottleneck.
- Operational complexity from asynchronous pipelines.

### Mitigations
- Source policy matrix + ingestion allowlist.
- Review queue prioritization by uncertainty and impact.
- Keep synchronous fallback path for reliability.

---

## 6) Migration Plan from Current Repo State

## Step 0: Stabilize interfaces (no behavior change)
- Introduce protocols/interfaces:
  - `RecordStore`, `CanonicalStore`, `GraphStore`, `VectorStore`, `ProvenanceStore`
- Keep stubs operational while wiring interfaces.

## Step 1: Persistence first
- Implement Postgres adapters and migrations.
- Switch ingestion API services from mocked acceptance to real persisted runs.
- Keep same API contract (`/ingest/literature`, `/ingest/prior-art`) to avoid client breakage.

## Step 2: Add dedup/provenance
- Insert dedup stage after canonicalization.
- Persist provenance events for parse and extraction steps.
- Add admin endpoint to inspect run lineage (read-only).

## Step 3: Graph population and retrieval replacement
- Replace `retrieve_stub` with pipeline orchestrator:
  - lexical candidates (Postgres)
  - graph expansion (Neo4j)
  - RRF merge
- Add optional vector branch when qdrant profile enabled.

## Step 4: Scoring + calibration
- Preserve existing whitespace formula as baseline model.
- Add calibrated wrapper and feature store.
- Gate deployment with calibration metrics.

## Step 5: Evaluation and cost gates as release criteria
- CI must publish eval artifacts and fail on threshold violations.
- Production run refuses execution if configured budget is missing.

---

## 7) Suggested Repository Changes (implementation-oriented)

- `src/innovation_graphrag/ingestion/connectors/*.py`
- `src/innovation_graphrag/ingestion/jobs.py`
- `src/innovation_graphrag/dedup/*.py`
- `src/innovation_graphrag/entities/*.py`
- `src/innovation_graphrag/provenance/store.py`
- `src/innovation_graphrag/storage/postgres/*.py`
- `src/innovation_graphrag/storage/neo4j/*.py`
- `src/innovation_graphrag/storage/qdrant/*.py` (optional)
- `src/innovation_graphrag/retrieval/orchestrator.py`
- `src/innovation_graphrag/retrieval/rerank.py`
- `src/innovation_graphrag/analysis/calibration.py`
- `src/innovation_graphrag/eval/*.py`
- `schemas/*.sql` + migration scripts
- `tests/integration/*` for compose-based end-to-end checks

---

## 8) Definition of Done by Phase
- **V1.1 DoD**: End-to-end ingestion persists records; dedup/provenance present; retrieval no longer stub.
- **V1.2 DoD**: Hybrid retrieval + rerank + calibration + cost gates enforced in CI/runtime.
- **V2 DoD**: Multi-source adaptive intelligence with human-in-loop improvements and SLA-backed freshness.

---

## 9) Non-goals (for scope control)
- No mandatory new infrastructure outside current compose stack in V1.x.
- No fully autonomous agentic decisioning without human review for high-impact outputs.
- No hard dependency on vector DB in baseline mode (must degrade gracefully).
