# Overnight Eval Design (Local, Minimal, Runnable)

_Date checked: 2026-02-16 (Europe/Belgrade)_

Goal: create a **small but decision-useful** benchmark for whitespace detection over science + patent corpora using the current local stack (Postgres + Neo4j + optional Qdrant).

---

## 1) What we are evaluating

We evaluate three layers separately (then jointly):

1. **Evidence retrieval quality** (can we fetch the right papers/patents?)
2. **Novelty/whitespace ranking quality** (do top opportunities match expert judgement?)
3. **Uncertainty quality** (does confidence match reality?)

This prevents masking failures where fluent explanations hide weak retrieval.

---

## 2) Minimal benchmark scope (fits local machine)

## 2.1 Domains (3)
Pick 3 domains with active science + patenting:
- Solid-state batteries
- mRNA delivery systems
- Carbon capture materials

## 2.2 Corpus size target (small but enough)
Per domain:
- 400 recent scientific works (OpenAlex; years 2020-2026)
- 300 patents/applications (PatentsView; years 2020-2026)

Total target:
- ~2,100 documents
- chunked into ~8k–15k chunks (depending on chunk size)

## 2.3 Time split
- Train/dev period: 2020-2024
- Test period: 2025-2026

Use this temporal split to avoid leakage and to simulate forward-looking whitespace decisions.

---

## 3) Dataset recipe (concrete)

## 3.1 Collection

### Science (OpenAlex)
Use:
- `concepts.id` or keyword filters per domain
- fields: `id, title, abstract_inverted_index, publication_year, cited_by_count, referenced_works, concepts, authorships`

### Patent (PatentsView PatentSearch API)
Use endpoints for patents/applications with:
- filters by CPC classes + keyword query
- fields: patent id/family, title, abstract/claims text, filing/grant date, assignee, inventors, cpc, citations

## 3.2 Canonicalization
For each record produce:
- `doc_id`
- `source_type` (`paper|patent`)
- `domain`
- `year`
- `title`
- `text`
- `metadata_json`

## 3.3 Chunking + graph extraction
- chunk size: 400-700 tokens, overlap 80
- extract entities/concepts/materials/methods
- create edges:
  - `DOC -> MENTIONS -> CONCEPT`
  - `DOC -> CITES -> DOC`
  - `PATENT -> HAS_CPC -> CPC`
  - `PAPER -> SIMILAR_TO -> PATENT` (embedding or lexical + threshold)

## 3.4 Label creation (minimal manual load)

Create **60 evaluation queries** total (20/domain):
- 20 factual prior-art queries
- 20 cross-source synthesis queries
- 20 whitespace-ranking queries

For each query, annotate:
- gold relevant docs (3-10)
- optional gold reasoning paths (1-3)
- for ranking tasks: top 5 opportunities with graded labels (0/1/2)

Annotation budget:
- ~6-8 hours total for one domain expert + one reviewer.

---

## 4) Benchmark tasks and metrics

## 4.1 Task A — Prior-art retrieval (local)
Input: focused claim/idea query
Output: ranked docs

Metrics:
- Recall@20
- nDCG@10
- MRR@10

## 4.2 Task B — Cross-source bridge retrieval (global)
Input: "connect science trend X to under-patented application Y"
Output: evidence bundle (papers + patents + graph paths)

Metrics:
- nDCG@10 (doc relevance)
- Path Hit@k (contains at least one gold bridge path)
- Evidence diversity (unique subtopics in top-k)

## 4.3 Task C — Whitespace opportunity ranking
Input: domain
Output: ranked opportunity candidates with score + uncertainty

Metrics:
- Precision@5
- nDCG@5 (graded labels)
- Spearman rho vs expert ranking
- Brier score / ECE for calibrated probability
- Selective risk curve (performance when abstaining high-uncertainty cases)

## 4.4 Ops metrics (must track)
- p50/p95 latency/query
- token/LLM cost per query
- retrieval source mix (% lexical/%vector/%graph used)

---

## 5) Baselines and ablations (mandatory)

## 5.1 Systems to compare
- **B0** lexical only (Postgres FTS)
- **B1** lexical + dense (Qdrant optional)
- **B2** B1 + graph expansion (Neo4j)
- **B3** B2 + facet reranker
- **B4** B3 + calibrated LTR + uncertainty

## 5.2 Ablations
- remove graph features from ranker
- remove facet reranker
- remove calibration
- remove uncertainty abstention

This isolates real value contributors.

---

## 6) Minimal local implementation plan

## 6.1 File artifacts to produce
- `artifacts/eval/queries.jsonl`
- `artifacts/eval/qrels.jsonl`
- `artifacts/eval/opportunity_labels.jsonl`
- `artifacts/eval/runs/<system>.jsonl`
- `artifacts/eval/metrics_summary.json`

## 6.2 JSONL schemas

### `queries.jsonl`
```json
{"query_id":"q001","task":"prior_art","domain":"solid_state_battery","text":"..."}
```

### `qrels.jsonl`
```json
{"query_id":"q001","doc_id":"paper:W123","grade":2}
```

### `opportunity_labels.jsonl`
```json
{"domain":"solid_state_battery","candidate_id":"opp_12","label":2,"notes":"high novelty + low patent crowding"}
```

### `runs/<system>.jsonl`
```json
{"query_id":"q001","doc_id":"paper:W123","rank":1,"score":12.41,"sources":["lex","graph"]}
```

## 6.3 Suggested script contract

Create (or extend) scripts:
- `scripts/build_eval_dataset.py`
- `scripts/run_eval.py --system B0|B1|...`
- `scripts/compute_metrics.py`

Output one markdown report:
- `artifacts/eval/REPORT.md`

---

## 7) Acceptance gates for “morning-go/no-go”

Ship v2 only if all hold on test split:

1. `B4` improves `nDCG@10` by >= 10% vs `B1` on Task B.
2. `B4` improves `Precision@5` by >= 15% vs `B1` on Task C.
3. Calibration quality: ECE <= 0.08 and better than uncalibrated baseline.
4. p95 latency increase <= 25% vs `B1` (or justified by clear quality lift).

If not met, keep simpler stack and iterate where ablations show strongest gain.

---

## 8) Fast-start annotation rubric (for consistency)

For relevance grade:
- `2` = directly supports/contradicts query claim or opportunity
- `1` = partially relevant context
- `0` = not relevant

For opportunity label:
- `2` = promising whitespace (novel + feasible + limited crowding)
- `1` = uncertain/mixed
- `0` = crowded or low-novelty

Require short text rationale for every `2` and every disagreement.

---

## 9) Practical notes for this stack

- Keep Postgres as source of truth for eval artifacts and labels.
- Keep Neo4j for path-based evidence and graph features.
- Add Qdrant only where dense retrieval measurably improves recall.
- Always log source attribution per hit (`lex|vec|graph`) to debug fusion failures.

---

## References (URLs + date checked)

1. GraphRAG-Bench (benchmark design + pipeline-level eval)  
   https://arxiv.org/abs/2506.02404  
   Checked: 2026-02-16

2. When to use Graphs in RAG (regime-dependent gains/limits)  
   https://arxiv.org/abs/2506.05690  
   Checked: 2026-02-16

3. GraphRAG original global/local idea  
   https://arxiv.org/abs/2404.16130  
   Checked: 2026-02-16

4. LightRAG dual-level retrieval + incremental update  
   https://arxiv.org/abs/2410.05779  
   Checked: 2026-02-16

5. KG²RAG seed-expand-organize retrieval  
   https://arxiv.org/abs/2502.06864  
   Checked: 2026-02-16

6. HippoRAG2 graph-memory retrieval  
   https://arxiv.org/abs/2502.14802  
   Checked: 2026-02-16

7. Scientific novelty detection dataset/retriever distillation  
   https://arxiv.org/abs/2505.24615  
   Checked: 2026-02-16

8. Literature-grounded novelty checker (facet reranking)  
   https://arxiv.org/abs/2506.22026  
   Checked: 2026-02-16

9. Patent novelty evaluation (claim vs prior art correspondence)  
   https://arxiv.org/abs/2502.06316  
   Checked: 2026-02-16

10. TRAQ conformal guarantee for RAG uncertainty  
    https://aclanthology.org/2024.naacl-long.210/  
    Checked: 2026-02-16

11. OpenAlex API docs (works + limits)  
    https://docs.openalex.org/api-entities/works  
    https://docs.openalex.org/how-to-use-the-api/api-overview  
    Checked: 2026-02-16

12. PatentsView PatentSearch API docs  
    https://search.patentsview.org/docs/docs/Search%20API/SearchAPIReference/  
    https://patentsview.org/apis/purpose  
    Checked: 2026-02-16
