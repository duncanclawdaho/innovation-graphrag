# Overnight Top 10 Next Tasks (Highest ROI from Current Codebase)

Prioritized for fastest path to a reliable productized v1 with minimal architecture creep.

## Do now (Top ROI)

1. **Fix and lock test/runtime environment bootstrap**
   - Add a single `uv`-based setup command and CI step so FastAPI tests always run.
   - Rationale: currently tests fail in clean env due to missing deps; this blocks trust.

2. **Add one docker-backed integration test for `execute_simple_topic_run`**
   - Assert Postgres + Neo4j writes + artifact output.
   - Rationale: highest confidence gain for daily operation.

3. **Unify health contract and tests**
   - Align `/health` tests with current payload (`ok` + services) and assert dependency checks.
   - Rationale: prevents silent contract drift and bad deploy signals.

4. **CLI-ify `simple_v1_topic` with explicit flags (`--topic`, `--max-literature`, `--run-id`, `--dry-run`)**
   - Rationale: enables predictable automation and repeatability.

5. **Replace hardcoded DB credentials and docker assumptions in run code**
   - Read env vars consistently; fail with actionable messages.
   - Rationale: removes brittle local-only behavior.

6. **Create SQL/Cypher schema bootstrap scripts (versioned)**
   - Move table/index creation out of runtime string concatenation.
   - Rationale: reduces operational risk and makes schema explicit.

7. **Add basic run manifest + error classification**
   - `SUCCESS | RETRYABLE_FAILURE | FATAL_FAILURE` plus counts and duration.
   - Rationale: huge ops/debug ROI with low effort.

## Do later (good ROI, after stability)

8. **Implement one real prior-art connector replacing static patent stubs**
   - Keep deterministic fixture path for tests.
   - Rationale: improves output realism while preserving reliability.

9. **Implement retrieval v1 (lexical + graph), keep vector optional**
   - Replace `retrieve_stub` with minimal deterministic orchestrator.
   - Rationale: unlocks meaningful retrieval without introducing heavy infra dependence.

10. **Add release gate job that checks quality/cost/latency thresholds**
   - Block release if thresholds fail.
   - Rationale: productization requires objective promotion criteria.

---

## Avoid (explicit anti-ROI for current stage)

1. Full dense architecture rollout (medallion + probabilistic resolution + calibration loop) before v1 daily reliability.
2. Advanced multi-source ingestion fanout before single-path stability.
3. Mandatory Qdrant/vector dependency in baseline releases.
4. Extensive microservice decomposition of current monolith.

**Rationale:** these add complexity faster than they reduce immediate delivery risk.

---

## Suggested sequencing (2 short sprints)

### Sprint A (stability first)
- Tasks: 1, 2, 3, 4, 5, 7
- Exit criteria: daily run succeeds reproducibly; tests green in clean env.

### Sprint B (controlled capability expansion)
- Tasks: 6, 8, 9, 10
- Exit criteria: schema/version discipline + non-stub retrieval + enforceable release gate.
