# Whitespace Improvement Backlog (Prioritized)

_Date: 2026-02-15_

Scoring method:
- **Impact**: 1 (low) to 5 (high)
- **Effort**: 1 (low) to 5 (high)
- **Priority score**: Impact / Effort

## Top 10 improvements (ranked)

| Rank | Improvement | Impact | Effort | Priority | Why now | Deliverable (docs-first) |
|---|---|---:|---:|---:|---|---|
| 1 | Add **query-intent routing** (factual vs synthesis vs whitespace) with retrieval mode selection | 5 | 2 | 2.50 | Prevents overusing expensive graph-global retrieval; aligns architecture to task | `docs/` spec: router decision table + API contract |
| 2 | Define **evidence bundle schema** for every opportunity score (citations, paths, contradiction set) | 5 | 2 | 2.50 | Enables explainability/auditability and better HITL review | Extend schema doc with `evidence_bundle` object |
| 3 | Replace fixed thresholds with **calibrated whitespace scoring** + confidence | 5 | 3 | 1.67 | Improves ranking reliability and reduces false positives | Scoring design note + calibration procedure |
| 4 | Add **dual-level GraphRAG retrieval** (entity-local + community-global) | 5 | 3 | 1.67 | Directly maps to SoTA gains for global synthesis | Retrieval design doc + mode-specific query templates |
| 5 | Define **benchmark suite** for opportunity mining (retrieval + ranking + grounding) | 5 | 3 | 1.67 | Creates measurable progress gates and anti-regression guardrails | Eval protocol + dataset schema + rubric |
| 6 | Add **ablation matrix** to evaluation plan (graph/no-graph, summaries on/off, hop depth) | 4 | 2 | 2.00 | Quickly identifies true value drivers vs complexity | Ablation matrix template in eval doc |
| 7 | Add **graph-guided expansion stage** for candidate evidence (seed -> expand -> rerank) | 4 | 3 | 1.33 | Improves coherence/diversity of retrieved evidence | Candidate-generation spec with budgets |
| 8 | Introduce **bridge-concept discovery** feature (paper momentum + low patent density) | 4 | 3 | 1.33 | High relevance to whitespace objective | Cypher patterns + scoring feature definition |
| 9 | Add **uncertainty-aware ranking output** (score, CI, data sufficiency flag) | 4 | 3 | 1.33 | Safer decision support for R&D/strategy | Output contract update + UI/API semantics |
| 10 | Define **human feedback loop** (expert adjudication -> periodic reweight/recalibration) | 4 | 3 | 1.33 | Keeps model aligned to real opportunity outcomes | Labeling workflow + retraining cadence doc |

## Suggested execution waves

### Wave 1 (fastest value, 1–2 weeks)
1. Query-intent router spec.
2. Evidence bundle schema.
3. Eval protocol v1 + ablation matrix.
4. Uncertainty fields in output contract.

### Wave 2 (core capability, 2–4 weeks)
5. Dual-level retrieval design.
6. Graph-guided expansion design.
7. Bridge-concept feature specification.
8. Calibrated scoring workflow.

### Wave 3 (operational maturity)
9. Human feedback/relabel loop.
10. Quarterly benchmark refresh + threshold tuning.

## Evaluation checkpoints tied to backlog

- **Checkpoint A (after Wave 1)**: docs-complete design review; all opportunity outputs have evidence+uncertainty contract.
- **Checkpoint B (after Wave 2)**: offline benchmark run comparing flat RAG vs hybrid GraphRAG modes.
- **Checkpoint C (after Wave 3)**: calibration and ranking stability across two evaluation cycles.

## Dependencies and risks

- Depend on high-quality entity/relation extraction quality; low extraction precision will cap GraphRAG gains.
- Need consistent paper/patent linking identifiers (DOI/family/CPC) to avoid graph fragmentation.
- Must avoid metric gaming: prioritize groundedness + ranking precision, not only answer fluency.

## References

See `docs/WHITESPACE_SOTA_2026.md` for the full cited source list (14 sources, checked 2026-02-15).
