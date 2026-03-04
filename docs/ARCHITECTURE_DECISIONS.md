# Architecture Decisions (ADR)

This file records key architectural decisions for evolving innovation-graphrag from simple v1 to dense multi-source intelligence.

---

## ADR-001: Adopt Medallion-style Data Lifecycle (Bronze/Silver/Gold)
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Current state has parse/upsert stubs and no explicit lifecycle between raw payloads, normalized docs, and derived intelligence objects.

### Decision
Use a three-layer lifecycle:
- **Bronze:** immutable raw source records + ingest metadata
- **Silver:** canonicalized and deduplicated records
- **Gold:** resolved graph entities, claims, opportunities, and scores

### Consequences
- Clear debugging and replay boundaries.
- Enables reliable backfills and model reprocessing.
- Requires additional storage and migration discipline.

---

## ADR-002: Postgres is System of Record; Neo4j for Relationship Intelligence
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
The compose stack already includes Postgres and Neo4j. Current storage is in-memory and retrieval is stubbed.

### Decision
- Persist authoritative records in Postgres.
- Use Neo4j for relationship-heavy traversals and graph analytics.
- Keep cross-store IDs deterministic and immutable.

### Consequences
- Better transactional integrity and auditability.
- Graph operations remain performant and expressive.
- Introduces dual-write consistency concerns; mitigated via idempotent upserts and parity tests.

---

## ADR-003: Keep Qdrant Optional (Profile-based), with Graceful Degradation
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Compose stack includes Qdrant under optional profile; some deployments may not enable vector infrastructure.

### Decision
- Vector retrieval path is optional.
- Retrieval orchestrator must run in lexical+graph mode when Qdrant is disabled.
- CI validates both modes.

### Consequences
- Lower barrier for local and constrained deployments.
- Slightly reduced semantic recall in no-vector mode.
- Requires explicit fallback behavior in ranking fusion.

---

## ADR-004: Two-Stage Resolution Strategy (Deterministic then Probabilistic)
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Multi-source data creates duplicates and alias drift; current code has no dedup or entity registry.

### Decision
- Stage 1 deterministic matching using stable IDs (DOI, patent ID, etc.).
- Stage 2 probabilistic matching with weighted similarity and thresholds.
- Borderline matches enter review queue; no silent hard merges.

### Consequences
- Improves precision while still recovering fuzzy matches.
- Supports explainable merge decisions.
- Adds complexity in threshold tuning and review workflow.

---

## ADR-005: Provenance is Mandatory for Every Derived Artifact
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Auditability and reproducibility are core for trust in opportunity recommendations; current provenance object is not persisted as a full lineage graph.

### Decision
Persist provenance events and links for all transformations:
- ingest
- parse/canonicalize
- dedup/resolve
- extraction
- scoring/ranking

Include model version, config hash, timestamp, and run ID.

### Consequences
- Enables “show your work” explanations and compliance readiness.
- Facilitates replay and regression analysis.
- Adds storage/write overhead (accepted tradeoff).

---

## ADR-006: Retrieval Uses Multi-Channel Candidate Generation + Fusion
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Single-channel retrieval misses relevant evidence in heterogeneous corpora.

### Decision
Use 3 candidate channels:
1. Lexical (Postgres FTS)
2. Vector (Qdrant, when enabled)
3. Graph expansion (Neo4j)

Fuse with reciprocal rank fusion, then rerank via feature model.

### Consequences
- Better recall and robustness to query types.
- More moving parts and observability requirements.
- Requires calibrated weight defaults and intent-aware tuning in later phase.

---

## ADR-007: Preserve Existing Whitespace Scoring as Baseline; Add Calibrated Layer
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
A baseline whitespace score exists and is already exposed by API.

### Decision
- Keep current formula as baseline signal.
- Introduce calibrated probability layer on top (initially logistic calibration).
- Externalize thresholds in config and gate releases on calibration metrics.

### Consequences
- Backward-compatible migration with improved decision quality.
- Requires labeled data and periodic recalibration.
- Provides safer rollout path than replacing score logic outright.

---

## ADR-008: Enforce Cost Guardrails as Runtime Policy, Not Documentation
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Dense pipelines can increase LLM and retrieval cost unpredictably.

### Decision
Implement executable budget policy:
- per-run and per-request token/model call caps
- model tier routing
- cache requirements for repeated prompts/inputs
- hard stop when budget exhausted

### Consequences
- Prevents uncontrolled spend and runaway jobs.
- May cut off low-priority explorations; acceptable in production mode.
- Requires budget observability in telemetry tables.

---

## ADR-009: Promotion Requires Evaluation Gates (Quality + Cost)
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Current repo has tests but no formal promotion gates tied to retrieval quality, calibration quality, and cost.

### Decision
A release is promotable only if it passes gates:
- Retrieval: Recall@k / nDCG@k / MRR thresholds
- Dedup/entity precision floor
- Calibration error/Brier limits
- Cost/query and latency ceilings

### Consequences
- Slower but safer releases.
- Forces disciplined benchmarking and artifact management.
- Reduces regression risk in production.

---

## ADR-010: API Contract Stability During Migration
- **Status:** Accepted
- **Date:** 2026-02-15

### Context
Existing endpoints (`/ingest/literature`, `/ingest/prior-art`, `/analysis/whitespace`) are in use and should not break while architecture evolves.

### Decision
- Keep endpoint contracts stable through V1.x.
- Replace internals behind service layer and adapters.
- Add new advanced endpoints as additive only.

### Consequences
- Enables incremental migration with minimal client impact.
- Requires compatibility test coverage.
- Some internal complexity retained for transition period.
