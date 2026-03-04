# Overnight Whitespace SoTA Notes (Implementation-First)

_Date checked: 2026-02-16 (Europe/Belgrade)_
_Project target stack: Postgres + Neo4j + optional Qdrant_

## 0) What this repo is today (and why upgrades matter)

Current code state is a deterministic weighted score (`whitespace_v1.py`) plus retrieval stubs (`retrieval/hybrid.py`).

Implication: we currently have **no learned ranking**, **no fusion calibration**, **no uncertainty**, and **no benchmarked evidence quality**. This creates high false-positive risk for "whitespace" opportunities.

---

## 1) High-signal 2024–2026 methods to steal now (science + patent novelty/whitespace)

## 1.1 Retrieval/indexing patterns that actually transfer

1. **Global+local GraphRAG routing**
   - Evidence: GraphRAG proposes entity graph + community summaries and shows gains on global corpus sensemaking questions.
   - Use here: route to
     - local/entity retrieval for prior-art style questions,
     - community/global retrieval for "where is whitespace?" synthesis.
   - Source: Edge et al. 2024/2025 update (arXiv:2404.16130).

2. **Dual-level retrieval with lightweight graph augmentation**
   - Evidence: LightRAG reports dual-level retrieval and incremental updates for speed/context balance.
   - Use here: keep BM25/vector fast path in Postgres/Qdrant, add graph-level expansion only when needed.
   - Source: Guo et al. (arXiv:2410.05779).

3. **Seed -> KG expansion -> organization retrieval**
   - Evidence: KG²RAG shows seed semantic retrieval + KG-guided expansion improves coherence/diversity.
   - Use here: start from top-k lexical/vector, expand 1–2 hops in Neo4j across CPC/topic/inventor/citation edges.
   - Source: Zhu et al. (arXiv:2502.06864, NAACL 2025).

4. **Graph-memory ranking (PPR-like) for associative retrieval**
   - Evidence: HippoRAG2 reports gains on associative and sense-making memory tasks while keeping factual performance competitive.
   - Use here: compute personalized PageRank from query-seed nodes as an additional feature for ranking.
   - Source: Gutiérrez et al. (arXiv:2502.14802, ICML 2025).

## 1.2 Novelty-specific (scientific + patent) signals

5. **Idea-level novelty retrieval (not just text similarity)**
   - Evidence: scientific novelty work (2025) highlights gap between lexical similarity and idea conception; uses distilled lightweight retriever.
   - Use here: train small domain retriever on pairwise "same-idea vs different-idea" examples from abstracts/claims.
   - Source: Liu et al. (arXiv:2505.24615).

6. **Facet-based reranking for novelty judgement**
   - Evidence: literature-grounded novelty checker reports lift from two-stage retrieval + facet reranker.
   - Use here: rerank by facets: problem, method, material/system, claimed effect, benchmark/evidence.
   - Source: Shahid et al. (arXiv:2506.22026).

7. **Claim-vs-prior-art correspondence as explicit task**
   - Evidence: patent novelty paper introduces benchmark from real examination cases; generative models better than pure classifiers for explanation.
   - Use here: evaluate novelty via claim element coverage against cited prior art, not single scalar similarity.
   - Source: Ikoma et al. (arXiv:2502.06316).

## 1.3 Evaluation realism (avoid GraphRAG hype traps)

8. **GraphRAG is not universally better**
   - Evidence: 2025 benchmark/comparative works stress GraphRAG wins only in certain regimes (multi-hop/global/context-structure rich tasks).
   - Use here: introduce mandatory intent router + ablations; default to cheaper non-graph path when equivalent.
   - Sources: GraphRAG-Bench (arXiv:2506.02404), When to use Graphs in RAG (arXiv:2506.05690).

---

## 2) Concrete modeling upgrades for this repo (no fluff)

## 2.1 Ranking/fusion stack v2 (drop-in architecture)

### Stage A — Candidate generation (parallel)
- **Postgres FTS (BM25-style ranking via `ts_rank_cd`)**: top 100
- **Qdrant dense retrieval** (optional): top 100
- **Neo4j graph expansion** from top seeds: top 100 nodes/docs by path score

### Stage B — Fusion
- Use **Weighted Reciprocal Rank Fusion (wRRF)**:

\[
score(d)=\sum_{s\in\{lex,vec,graph\}} w_s \cdot \frac{1}{k + rank_s(d)}
\]

- Start defaults: `k=60`, `w_lex=1.0`, `w_vec=1.0`, `w_graph=1.2` (tune on dev).

### Stage C — Facet reranking (cross-encoder or LLM scorer)
For each query-doc pair, score facets in [0,1]:
- problem overlap
- method/mechanism overlap
- material/technology overlap
- evidence strength
- temporal relevance

Final rerank score = weighted facet sum + normalized wRRF score.

### Stage D — Opportunity ranker (learning-to-rank)
Train `XGBoost rank:ndcg` or LightGBM lambdarank with groups per query/topic.

Recommended feature blocks:
- retrieval: fused score, per-source ranks, overlap counts
- graph: PPR, betweenness of bridge node, path rarity
- novelty: semantic distance to nearest patent family + nearest paper cluster centroid
- whitespace economics: science momentum (time derivative), patent crowding (family density), translation lag
- quality: citation velocity, retraction/contradiction flags if available

## 2.2 Calibration upgrades

1. **Score calibration**
   - Fit isotonic (or Platt) on held-out relevance/novelty labels.
   - Store calibrated probability `p_opportunity`.

2. **Band calibration**
   - Replace hardcoded thresholds with target precision bands:
     - High: calibrated p where Precision@k >= desired threshold (e.g., 0.75)
     - Medium/Low similarly from validation curves.

3. **Per-domain calibration**
   - Maintain separate calibrators for each domain (battery, oncology, etc.) to reduce shift.

## 2.3 Uncertainty upgrades (practical)

Expose three uncertainty channels in API:

- `epistemic_uncertainty`: bootstrap variance across ranker resamples/seeds.
- `retrieval_uncertainty`: disagreement across lexical/vector/graph rankings (e.g., rank variance / Jensen-Shannon on source posteriors).
- `coverage_uncertainty`: claim/facet coverage gap (missing evidence for key facets).

Optional statistically valid layer:
- add **conformal wrappers** for decision sets / risk control (inspired by TRAQ-style RAG calibration).

Output contract suggestion:
```json
{
  "opportunity_score": 0.78,
  "p_opportunity": 0.74,
  "uncertainty": {
    "epistemic": 0.09,
    "retrieval": 0.12,
    "coverage": 0.18
  },
  "priority": "high",
  "data_sufficiency": "medium"
}
```

## 2.4 Minimal schema/infra deltas (compatible with current stack)

### Postgres
- tables: `doc_chunk`, `retrieval_run`, `rank_features`, `labels`, `calibration_bins`
- indexes: `GIN(to_tsvector(...))`, btree on `(domain, year)`

### Neo4j
- add node labels/properties used in scoring:
  - `:Concept {name, domain}`
  - `:PatentFamily {family_id, cpc_codes, year}`
  - `:Work {openalex_id, year}`
- edge weights: `MENTIONS`, `CITES`, `SIMILAR_TO`, `TRANSLATES_TO`

### Qdrant (optional)
- collections:
  - `work_chunks` (dense embeddings)
  - `patent_claim_chunks`
- payload fields: `domain`, `year`, `source_type`, `doc_id`

---

## 3) 10-day execution plan

- **Day 1-2**: implement candidate generation + wRRF fusion + logging of per-source ranks.
- **Day 3-4**: facet reranker (prompt-based first, then small model if needed).
- **Day 5-6**: LTR training pipeline + feature store table.
- **Day 7**: isotonic calibration + threshold derivation.
- **Day 8**: bootstrap uncertainty + API schema extension.
- **Day 9**: ablations (no-graph / graph / graph+rerank / graph+rerank+calibration).
- **Day 10**: freeze baseline and document target metrics.

---

## 4) Risks to watch (specific)

- Graph expansion can over-amplify popular hubs (high-degree CPC/classes) -> cap degree-normalized contributions.
- Patent citation lag biases "novelty" for recent filings -> use time-aware features and right-censoring flags.
- LLM facet rerankers may be fluent but unstable -> keep deterministic feature fallback and track drift.

---

## References (URLs + date checked)

1. Edge et al., **From Local to Global: A Graph RAG Approach to Query-Focused Summarization** (arXiv:2404.16130)  
   https://arxiv.org/abs/2404.16130  
   Checked: 2026-02-16

2. Guo et al., **LightRAG: Simple and Fast Retrieval-Augmented Generation** (arXiv:2410.05779)  
   https://arxiv.org/abs/2410.05779  
   Checked: 2026-02-16

3. Gutiérrez et al., **From RAG to Memory (HippoRAG 2)** (arXiv:2502.14802)  
   https://arxiv.org/abs/2502.14802  
   Checked: 2026-02-16

4. Zhu et al., **Knowledge Graph-Guided Retrieval Augmented Generation (KG²RAG)** (arXiv:2502.06864)  
   https://arxiv.org/abs/2502.06864  
   Checked: 2026-02-16

5. Xiao et al., **GraphRAG-Bench** (arXiv:2506.02404)  
   https://arxiv.org/abs/2506.02404  
   Checked: 2026-02-16

6. Zhang et al., **When to use Graphs in RAG** (arXiv:2506.05690)  
   https://arxiv.org/abs/2506.05690  
   Checked: 2026-02-16

7. Liu et al., **Harnessing Large Language Models for Scientific Novelty Detection** (arXiv:2505.24615)  
   https://arxiv.org/abs/2505.24615  
   Checked: 2026-02-16

8. Shahid et al., **Literature-Grounded Novelty Assessment of Scientific Ideas** (arXiv:2506.22026)  
   https://arxiv.org/abs/2506.22026  
   Checked: 2026-02-16

9. Ikoma et al., **Can AI Examine Novelty of Patents?** (arXiv:2502.06316)  
   https://arxiv.org/abs/2502.06316  
   Checked: 2026-02-16

10. Li et al., **TRAQ: Trustworthy Retrieval Augmented Question Answering via Conformal Prediction** (NAACL 2024)  
    https://aclanthology.org/2024.naacl-long.210/  
    Checked: 2026-02-16

11. Rackauckas, **RAG-Fusion: a New Take on Retrieval-Augmented Generation** (arXiv:2402.03367)  
    https://arxiv.org/abs/2402.03367  
    Checked: 2026-02-16

12. OpenAlex API docs (works + API overview)  
    https://docs.openalex.org/api-entities/works  
    https://docs.openalex.org/how-to-use-the-api/api-overview  
    Checked: 2026-02-16

13. PatentsView PatentSearch API docs  
    https://search.patentsview.org/docs/docs/Search%20API/SearchAPIReference/  
    https://patentsview.org/apis/purpose  
    Checked: 2026-02-16

14. Neo4j GraphRAG Python docs  
    https://neo4j.com/docs/neo4j-graphrag-python/current/  
    Checked: 2026-02-16
