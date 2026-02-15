# Implementation Plan

## Objective
Build a production-ready GraphRAG system for scientific literature + prior art ingestion, retrieval, and whitespace opportunity detection.

## Phase 0 — Setup (Done)
1. Create repository and base structure.
2. Install Codex CLI.
3. Create Codex orchestration skill scaffold.
4. Define agent roles and prompts.

## Phase 1 — Foundations (Week 1)
### Task 1.1 Data contracts
- Define canonical document schema (paper/patent).
- Define provenance schema.
- Define extraction JSON schema.

### Task 1.2 Storage bootstrap
- Postgres schema for metadata/provenance.
- Graph schema (labels/edges/properties).
- Vector schema and payload conventions.

### Task 1.3 Connector stubs
- OpenAlex connector
- Crossref connector
- Patent source connector (Lens/USPTO placeholder)

## Phase 2 — Extraction pipeline (Week 2-3)
### Task 2.1 Parsing
- PDF/XML normalization
- Section segmentation

### Task 2.2 Structured extraction
- Entity extraction
- Relation extraction
- Claim extraction
- Confidence scoring + HITL queue

## Phase 3 — GraphRAG retrieval (Week 3-4)
### Task 3.1 Hybrid retrieval
- BM25 + vectors + graph traversal

### Task 3.2 Query planner
- factual QA
- prior-art query
- novelty/whitespace query

## Phase 4 — Whitespace engine (Week 4-5)
### Task 4.1 Scoring
- Science momentum
- Patent saturation
- Translation gap
- Feasibility/risk

### Task 4.2 Opportunity ranking output
- Evidence path
- Explainability fields

## Phase 5 — Hardening (Week 6)
- Eval harness
- Monitoring and alerts
- Cost controls
- Governance checks
