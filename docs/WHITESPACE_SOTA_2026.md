# GraphRAG Whitespace SoTA Review (2024–2026)

_Date: 2026-02-15_

## 1) Executive summary

This repo has a solid scaffold, but its current whitespace analysis and retrieval are still v0-level (single-pass weighted scoring, retrieval stubs, no benchmarked graph-aware evaluation). The biggest opportunity is to move from **"feature-weighted scoring"** to **"evidence-grounded opportunity inference"** using modern GraphRAG patterns from 2024–2026:

- hierarchical/community graph retrieval for global questions,
- dual-level retrieval (entity-level + community-level),
- graph-memory ranking (e.g., Personalized PageRank variants),
- benchmark-driven iteration (GraphRAG-Bench style tasks + domain eval set),
- calibrated scoring + uncertainty + ablations.

## 2) Current-repo whitespace (gaps)

Observed from current code/docs:
- `analysis/whitespace.py`: linear raw formula only.
- `analysis/whitespace_v1.py`: deterministic weighted score + thresholds, no learning/calibration, no uncertainty.
- `retrieval/hybrid.py`: lexical/vector/graph placeholders.
- docs describe intended graph schema and cypher ideas, but no linked eval protocol.

Implication: high risk of **false positives** in "opportunity" ranking, weak explainability under audit, and no measurable retrieval/scoring quality trajectory.

## 3) 2024–2026 SoTA patterns relevant to whitespace/opportunity mining

1. **Global+local graph retrieval beats flat retrieval for corpus-level synthesis tasks** (Microsoft GraphRAG).
2. **Lightweight dual-level GraphRAG can improve latency/efficiency while preserving context quality** (LightRAG).
3. **Graph-memory retrieval (HippoRAG/HippoRAG2) improves associative/sense-making retrieval over pure dense retrieval**.
4. **Tree/hierarchy summarization retrieval (RAPTOR) helps long-document abstraction and multi-hop composition**.
5. **Recent comparative studies show GraphRAG is not universally better than RAG; gains are task- and data-structure-dependent**.
6. **Benchmarks are maturing (GraphRAG-Bench), enabling task-specific choices instead of architecture-by-hype**.
7. **Practical ecosystem support is now available in Neo4j, LlamaIndex, LangChain integrations**, reducing implementation risk for graph extraction/retrieval pipelines.

## 4) Recommended upgrades for this repo (concrete)

### A. Retrieval/indexing upgrades
- Add **community/hierarchy index** (document chunks -> entities -> communities -> summaries).
- Add **dual retrieval mode**:
  - local/entity-path retrieval for factual queries,
  - global/community-summary retrieval for theme/opportunity queries.
- Add **graph expansion policy** (seed chunks + relation-guided expansion, KG2RAG style).

### B. Whitespace scoring upgrades
- Move from fixed weights to **calibrated scoring model**:
  - retain interpretable features,
  - fit/calibrate on judged opportunities,
  - output confidence intervals.
- Add **evidence bundle per score** (top supporting papers/patents, graph paths, contradictory evidence).
- Split score into two layers:
  - **Opportunity Potential** (momentum, gap, novelty),
  - **Execution Risk** (feasibility, IP crowding, translational friction).

### C. Evaluation upgrades
- Build a **domain benchmark set** (science+patent questions and opportunity-ranking tasks).
- Measure retrieval, answer quality, and ranking quality jointly.
- Run ablations for graph construction, community summaries, and traversal depth.

## 5) Evaluation plan (minimum viable, then full)

### 5.1 Metrics
- **Retrieval**: Recall@k, nDCG@k, path coverage (gold evidence path hit-rate).
- **Generation/analysis**: groundedness/citation precision, contradiction rate, completeness.
- **Whitespace ranking**: Precision@k for top opportunities, Spearman correlation with expert ranking, calibration error (ECE/Brier).
- **Ops**: latency p50/p95, token cost per query, index update time.

### 5.2 Benchmark design
- Create 3 task families:
  1. **Factual prior-art retrieval** (entity-level).
  2. **Cross-source synthesis** (paper↔patent bridging, translation gap).
  3. **Opportunity ranking** (top-N candidate spaces with expert labels).
- Data slices:
  - recent-only (last 3 years),
  - long-tail sparse domains,
  - high-crowding domains.

### 5.3 Required ablations
- Flat RAG vs GraphRAG-local vs GraphRAG-global vs hybrid routing.
- With/without community summaries.
- Traversal depth (1/2/3 hops) and expansion budget.
- Fixed weights vs calibrated model.
- With/without uncertainty estimation.

### 5.4 Success gates
- +10% nDCG@10 on opportunity retrieval.
- +15% Precision@10 on opportunity ranking.
- <=15% latency increase at equal or lower token cost/query via routing.
- Calibration error reduction >=20% vs v1 score.

## 6) Adoption guidance for this codebase

Near-term (docs+design):
1. Define query-intent router contract in docs.
2. Define evidence bundle schema for whitespace outputs.
3. Define eval dataset schema + annotation rubric.
4. Define scoring calibration workflow (offline) and acceptance thresholds.

Mid-term (implementation-ready docs):
1. Cypher/query templates for community retrieval and bridge-concept detection.
2. Candidate generation pipeline spec (seed -> expand -> rerank -> score).
3. Human review loop spec for top opportunities and label capture.

---

## Sources (2024–2026) and relevance

All links checked on **2026-02-15**.

1. Edge et al., **From Local to Global: A Graph RAG Approach to Query-Focused Summarization** (arXiv:2404.16130)  
   URL: https://arxiv.org/abs/2404.16130  
   Why relevant: foundational community/hierarchical GraphRAG pattern.

2. Microsoft GraphRAG (official repo/docs)  
   URL: https://github.com/microsoft/graphrag  
   Why relevant: practical pipeline architecture used in production experiments.

3. Guo et al., **LightRAG: Simple and Fast Retrieval-Augmented Generation** (arXiv:2410.05779)  
   URL: https://arxiv.org/abs/2410.05779  
   Why relevant: dual-level retrieval + incremental update framing.

4. Gutiérrez et al., **HippoRAG** (arXiv:2405.14831)  
   URL: https://arxiv.org/abs/2405.14831  
   Why relevant: graph-memory retrieval and Personalized PageRank use.

5. Gutiérrez et al., **From RAG to Memory (HippoRAG 2)** (arXiv:2502.14802)  
   URL: https://arxiv.org/abs/2502.14802  
   Why relevant: improved factual + associative performance tradeoff.

6. Sarthi et al., **RAPTOR** (arXiv:2401.18059; ICLR 2024)  
   URL: https://arxiv.org/abs/2401.18059  
   Why relevant: hierarchical abstraction for long-context retrieval.

7. Han et al., **RAG vs. GraphRAG: A Systematic Evaluation and Key Insights** (arXiv:2502.11371)  
   URL: https://arxiv.org/abs/2502.11371  
   Why relevant: shows where GraphRAG helps vs where vanilla RAG remains stronger.

8. Zhang et al., **When to use Graphs in RAG** (arXiv:2506.05690)  
   URL: https://arxiv.org/abs/2506.05690  
   Why relevant: scenario-based guidance + benchmark perspective.

9. He et al., **GraphRAG-Bench** (arXiv:2506.02404)  
   URL: https://arxiv.org/abs/2506.02404  
   Why relevant: benchmark design for domain-specific graph reasoning.

10. Zhu et al., **KG²RAG: Knowledge Graph-Guided Retrieval Augmented Generation** (arXiv:2502.06864)  
    URL: https://arxiv.org/abs/2502.06864  
    Why relevant: seed+graph-expansion retrieval strategy for coherent evidence bundles.

11. Han et al., **Graph Retrieval-Augmented Generation: A Survey** (arXiv:2408.08921)  
    URL: https://arxiv.org/abs/2408.08921  
    Why relevant: taxonomy and design space map for architecture decisions.

12. Neo4j, **neo4j-graphrag-python docs**  
    URL: https://neo4j.com/docs/neo4j-graphrag-python/current/  
    Why relevant: mature implementation patterns for graph/vector retrievers.

13. LlamaIndex, **PropertyGraphIndex guide**  
    URL: https://developers.llamaindex.ai/python/framework/module_guides/indexing/lpg_index_guide/  
    Why relevant: extraction + property-graph orchestration patterns.

14. LangChain, **Graph RAG retriever integration docs**  
    URL: https://docs.langchain.com/oss/python/integrations/retrievers/graph_rag  
    Why relevant: traversal-aware retriever patterns and integration options.
