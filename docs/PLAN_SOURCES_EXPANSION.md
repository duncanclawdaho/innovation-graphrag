# Innovation GraphRAG: Sources Expansion Plan

**Goal:** Expand ingestion capabilities beyond OpenAlex to include Semantic Scholar, arXiv, and Crossref. Remove mock endpoints and validate with tests.

## 1. Source Integration
- [x] **OpenAlex**: Implemented (Author/Concept/Institution extraction added).
- [x] **Semantic Scholar**:
    - [x] Create `ingestion/semanticscholar.py` client.
    - [x] Create parser in `ingestion/parsers.py`.
    - [x] Update `api/services.py` to support `source=semanticscholar`.
- [x] **arXiv**:
    - [x] Create `ingestion/arxiv.py` client (xml export).
    - [x] Create parser in `ingestion/parsers.py`.
    - [x] Update `api/services.py`.
- [ ] **Crossref**: (Deferred for now)
    - [ ] Create `ingestion/crossref.py` client.
- [ ] **PatentsView**:
    - [x] Create `ingestion/patentsview.py` client.
    - [x] Create parser in `ingestion/parsers.py`.
    - [x] Update `api/services.py`.
    - [ ] **Blocked**: API now requires a key (HTTP 403) and legacy endpoint is 410 Gone. Need to request key or find alternative.

## 2. Storage & Graph
- [x] **SQLite Adapter**: Implemented as fallback.
- [ ] **Neo4j**: Fix Docker connectivity or document "SQLite-first" local dev mode.
- [ ] **Unified Schema**: Ensure all parsers map to `CanonicalDocument` with rich Authors/Concepts. (Done for current parsers)

## 3. Analysis & Logic
- [x] **Remove Mocks**: Removed `/opportunities/mock`. Added `/stats` real endpoint.
- [ ] **Whitespace Algorithm**: Connect `analysis/whitespace.py` to real DB stats (citation counts, concept density).

## 4. Testing & Quality
- [x] **Unit Tests**: Test new parsers (Semantic Scholar, arXiv).
- [x] **Integration Tests**: Test full pipeline with real (or VCR-recorded) network calls.
- [x] **CI**: `make test` must pass. (Passed)

## 5. Showcase
- [ ] Demonstrate multi-source ingestion for a single topic (e.g., "Generative Biology").
- [ ] Show consolidated graph query (Papers from ArXiv + Metadata from SemScholar).
