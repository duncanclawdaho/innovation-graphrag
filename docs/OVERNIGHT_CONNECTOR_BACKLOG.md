# Overnight Connector Expansion Backlog (Post-V1 Validation)

_Date: 2026-02-16_

This backlog defines a concrete, phased connector expansion plan for `innovation-graphrag` after V1 validation, focused on:
- OpenAlex, Crossref, Semantic Scholar, PubMed, arXiv
- Lens, EPO OPS, USPTO PatentsView, WIPO/PATENTSCOPE
- Google Scholar / Google Patents noted only as feasibility + compliance risks

Complexity scale: **S / M / L / XL** (roughly 1–2d / 3–5d / 1–2w / 2w+)

---

## Phase 0 — Connector Framework Hardening (Prerequisite)

### TKT-00: Source Connector Interface v2 + Run Ledger Contract
- **Scope**
  - Define common connector contract under `src/innovation_graphrag/ingestion/connectors/`:
    - `fetch_page(query, cursor, page_size) -> SourcePage`
    - `normalize_raw(raw) -> source-typed DTO`
    - `to_canonical(dto) -> CanonicalDocument`
  - Standardize `source_cursor`, `request_fingerprint`, `rate_limit_state`, `retrieval_ts` fields.
  - Add source-aware retry policy (429/5xx + backoff + jitter).
- **Acceptance criteria**
  - All existing OpenAlex flow migrated to new interface without behavior regression.
  - Unified ingest run payload includes source, cursor, row count, and failure reason.
- **Test strategy**
  - Unit tests for connector protocol conformance.
  - Contract tests with mocked pagination/retry scenarios.
- **Estimated complexity**: **M**
- **Risks**
  - Interface churn may break current scripts/CLI.
  - Inconsistent cursor semantics across APIs.

### TKT-01: Canonical ID + Dedup Key Strategy for Multi-Source
- **Scope**
  - Define deterministic doc identity hierarchy:
    - papers: DOI > PMID > arXiv > source-native id > normalized title+year hash
    - patents: publication > application > family > source-native id
  - Persist `source_record_id` and `identity_confidence` per ingest.
- **Acceptance criteria**
  - Identity assignment deterministic across repeated runs.
  - Duplicate candidates from at least 3 literature and 2 patent sources cluster correctly in test fixtures.
- **Test strategy**
  - Golden fixture tests for collisions/alias cases.
  - Property tests for normalization edge-cases (case, punctuation, prefixes).
- **Estimated complexity**: **M**
- **Risks**
  - False merges for short/common titles.
  - Over-fragmentation when identifiers are missing.

---

## Phase 1 — Literature Connectors (High value, low compliance risk)

### TKT-10: Crossref Connector (works endpoint)
- **Scope**
  - Implement Crossref REST connector with cursor pagination and selective fields.
  - Map DOI/title/abstract/date/language/type/container/authors/references into canonical paper schema.
  - Capture license + publisher provenance when available.
- **Acceptance criteria**
  - Ingest >= 10k records in batch mode with resumable cursor.
  - Canonical mapping coverage: `doc_id`, `title`, `pub_date`, `identifiers.doi`, `sections` for all valid rows.
- **Test strategy**
  - Mocked API tests for cursor exhaustion, partial metadata, malformed dates.
  - One integration test against live endpoint (small capped query).
- **Estimated complexity**: **M**
- **Risks**
  - Highly variable metadata quality by publisher/member.
  - Abstract often absent or JATS-encoded.

### TKT-11: Semantic Scholar Connector (Graph API)
- **Scope**
  - Implement paper search + detail hydration using explicit field lists.
  - Map external IDs (DOI/ArXiv/PubMed), citation/ref edges, venue, authors.
  - Add optional citation graph enrichment mode (budget-capped).
- **Acceptance criteria**
  - Connector supports both query-based and ID-based fetch.
  - `identifiers` merged safely with existing OpenAlex/Crossref records.
- **Test strategy**
  - Unit tests for field projection and missing-field tolerance.
  - Integration test for citation edge extraction on a known paper set.
- **Estimated complexity**: **L**
- **Risks**
  - Rate limits and API key quotas.
  - Schema evolution of fields in API responses.

### TKT-12: PubMed Connector (NCBI E-utilities)
- **Scope**
  - Implement `esearch` -> `efetch` pipeline (PMID list to XML/JSON records).
  - Map PMID, DOI (if present), article title, abstract, journal, date, language.
  - Add robust XML parser fallback for mixed PubDate formats.
- **Acceptance criteria**
  - End-to-end ingest handles date variants (`YYYY`, `YYYY Mon`, MedlineDate text).
  - `identifiers.pmid` set on all PubMed-origin records.
- **Test strategy**
  - XML fixture tests for schema irregularities.
  - Integration test with query + bounded PMID sample.
- **Estimated complexity**: **L**
- **Risks**
  - XML complexity and date normalization edge-cases.
  - Throughput constraints without batching and history server usage.

### TKT-13: arXiv Connector (Atom API)
- **Scope**
  - Implement arXiv query connector over Atom feed.
  - Map arXiv id, title, summary, published/updated, authors, categories, DOI when present.
  - Add `preprint_of` link logic when DOI matches published article.
- **Acceptance criteria**
  - arXiv records produce canonical `paper` docs with `identifiers.arxiv`.
  - Category tags available in payload for downstream concept extraction.
- **Test strategy**
  - Unit tests for Atom parsing, namespaced fields, absent DOI.
  - Integration smoke test with category query and max-results cap.
- **Estimated complexity**: **M**
- **Risks**
  - No guaranteed DOI/journal metadata.
  - Preprint-version duplication.

### TKT-14: Literature Cross-Source Merge (OpenAlex/Crossref/S2/PubMed/arXiv)
- **Scope**
  - Implement merge policy for multi-source literature:
    - trust-ranked field precedence + provenance per field
    - conflict handling (title/date/abstract variants)
  - Persist `source_evidence[]` trail for each canonical record.
- **Acceptance criteria**
  - Same DOI from >=3 sources collapses into one canonical document.
  - Provenance can trace each canonical field to contributing source.
- **Test strategy**
  - Scenario tests with intentionally conflicting metadata.
  - Regression tests on V1 topic run to ensure no data loss.
- **Estimated complexity**: **L**
- **Risks**
  - Incorrect precedence can degrade quality.
  - Provenance payload growth/perf overhead.

---

## Phase 2 — Patent Connectors (Core prior-art expansion)

### TKT-20: Lens Connector (Patents + Scholar bridge)
- **Scope**
  - Implement Lens API connector for patent metadata (and optional scholar linkage where available).
  - Map publication/app/family IDs, title, abstract, claims snippets, applicants/inventors, IPC/CPC.
  - Enable paper↔patent linkage signals using shared identifiers/citations.
- **Acceptance criteria**
  - Patent records ingest with required canonical `patent` fields and non-empty `claims` when available.
  - Jurisdiction + classification metadata captured for >90% of records in validation sample.
- **Test strategy**
  - Mock API tests for auth, pagination, missing-claims behavior.
  - Integration test with one narrow technology query.
- **Estimated complexity**: **L**
- **Risks**
  - Token/auth setup and rate limits.
  - Field availability may vary by jurisdiction/document kind.

### TKT-21: USPTO PatentsView Connector
- **Scope**
  - Implement PatentsView query client for patents, assignees, inventors, CPC classes.
  - Normalize US grant/application records into canonical patent schema.
  - Add US-focused enrichment path for assignee disambiguation.
- **Acceptance criteria**
  - Connector supports field projection and filter composition.
  - Canonical patent mapping passes schema validation with representative US dataset.
- **Test strategy**
  - Unit tests for query builder and parser.
  - Integration smoke test for CPC-filtered sample.
- **Estimated complexity**: **M**
- **Risks**
  - Endpoint/version differences (legacy vs beta).
  - US-only coverage may bias downstream analytics.

### TKT-22: EPO OPS Connector
- **Scope**
  - Implement EPO OPS connector for bibliographic, abstract, claims/description fetch paths.
  - Parse publication references, applicants, inventors, IPC/CPC, priority dates.
  - Add throttling guardrails per OPS fair-use limits.
- **Acceptance criteria**
  - Bibliographic ingestion stable with resumable pagination/cursors.
  - Optional full-text pulls (claims/description) feature-flagged and budget-limited.
- **Test strategy**
  - Unit tests for XML namespace parsing and docdb/epodoc formats.
  - Integration test on small set of known publication numbers.
- **Estimated complexity**: **XL**
- **Risks**
  - OPS auth/throttling constraints.
  - XML/document format variability across authorities.

### TKT-23: WIPO/PATENTSCOPE Connector
- **Scope**
  - Implement PATENTSCOPE connector for PCT/international coverage.
  - Map publication/application references, applicants, inventors, IPC, abstract, claims where accessible.
  - Include language normalization for multilingual PCT records.
- **Acceptance criteria**
  - PCT sample ingestion yields canonical patent records with stable IDs.
  - Multi-language titles/abstracts stored with selected canonical language and provenance.
- **Test strategy**
  - Fixture tests for multilingual content and missing-claim records.
  - Integration smoke test for PCT query window.
- **Estimated complexity**: **XL**
- **Risks**
  - API access mode/limits may differ by account.
  - Translation/language inconsistencies.

### TKT-24: Patent Cross-Source Merge (Lens/EPO/USPTO/WIPO)
- **Scope**
  - Implement family/publication-level merge for patent duplicates.
  - Normalize jurisdiction prefixes/kind codes.
  - Conflict policy for claims text variants and assignee names.
- **Acceptance criteria**
  - Same family across at least 2 patent sources dedups into one canonical record (with alias refs preserved).
  - No loss of jurisdiction-specific metadata after merge.
- **Test strategy**
  - Golden tests for family merge edge-cases.
  - Diff tests ensuring all source identifiers remain reachable in provenance.
- **Estimated complexity**: **L**
- **Risks**
  - Family reconstruction errors.
  - Claims mismatch across authorities.

---

## Phase 3 — Operations, Quality Gates, and Release Readiness

### TKT-30: Connector Quality Gate Suite
- **Scope**
  - Add per-connector CI suite: schema conformity, null-rate thresholds, identifier coverage, duplicate rate.
  - Publish scorecard artifact per run under `artifacts/evals/connectors/`.
- **Acceptance criteria**
  - Every connector has baseline test + quality metrics in CI.
  - Build fails when quality thresholds regress.
- **Test strategy**
  - CI pipeline tests with static fixtures + synthetic bad payloads.
- **Estimated complexity**: **M**
- **Risks**
  - Overly strict thresholds can block legitimate upstream changes.

### TKT-31: Incremental Refresh + Backfill Scheduler
- **Scope**
  - Implement source-specific watermark strategy (`updated_since`, cursor checkpoint).
  - Add resumable backfill jobs per source family (literature/patent).
- **Acceptance criteria**
  - Interrupted runs resume without duplicate explosion.
  - Daily incremental mode and bounded backfill mode both supported.
- **Test strategy**
  - End-to-end replay tests with induced failures/restarts.
- **Estimated complexity**: **L**
- **Risks**
  - Cursor invalidation between runs.
  - Inconsistent update semantics per source.

### TKT-32: Observability + Incident Runbooks for Connectors
- **Scope**
  - Metrics: records/min, error class rates, 429/5xx counts, retry depth, freshness lag.
  - Runbooks for auth failure, schema drift, quota exhaustion.
- **Acceptance criteria**
  - Dashboards + alert thresholds exist for all production connectors.
  - Oncall can diagnose top 5 failure modes from runbook.
- **Test strategy**
  - Chaos-style tests by injecting HTTP failures/timeouts.
- **Estimated complexity**: **M**
- **Risks**
  - Alert fatigue if thresholds are poorly tuned.

---

## Compliance and Feasibility Notes (Non-implementation)

### Google Scholar (feasibility/risk only)
- **Status**: Do not implement direct automated scraping/querying in connector roadmap.
- **Risk**: Terms and anti-automation restrictions; high operational and compliance risk.
- **Safe alternatives**: OpenAlex, Crossref, Semantic Scholar, PubMed, arXiv.

### Google Patents (feasibility/risk only)
- **Status**: Do not build UI scraping connector.
- **Risk**: unclear/fragile automation posture for scraping web interface; maintenance burden.
- **Safe alternatives**: Lens, EPO OPS, USPTO PatentsView, WIPO/PATENTSCOPE, and official/public patent datasets.

---

## Suggested sequencing (execution order)
1. **Phase 0** (TKT-00..01)
2. **Phase 1** (TKT-10..14)
3. **Phase 2** (TKT-20..24)
4. **Phase 3** (TKT-30..32)

This sequence minimizes rework by stabilizing interface + identity first, then scaling source breadth, then hardening operations.
