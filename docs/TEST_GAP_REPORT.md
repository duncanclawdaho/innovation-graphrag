# Test Gap Report

## Current status

- Added failure-mode and edge-case coverage for whitespace scoring, API validation paths, and OpenAlex ingestion parsing/iteration.
- Full suite passes locally (`28/28`).

## Remaining gaps (next 5 high-value tests)

1. **OpenAlex network error propagation**
   - Simulate `urlopen` raising timeout/socket errors and assert `OpenAlexError` includes actionable context.

2. **OpenAlex non-object JSON root**
   - Return JSON array/string root and verify `OpenAlexError("response root is not a JSON object")` path.

3. **`iter_works` pagination stop conditions**
   - Add explicit test for `max_pages` cutoff and for defensive stop when `next_cursor` repeats current cursor.

4. **Whitespace API priority boundary assertions**
   - For `/analysis/whitespace`, use payloads that produce scores near 0.3 and 0.6 and assert exact `low/medium/high` transitions.

5. **Ingest model max-length constraints**
   - Validate rejection when `query`, `technology_area`, or `assignee` exceed configured `max_length` limits.

## Out of scope intentionally left untouched

- No refactors to scoring/service architecture.
- No persistence/integration tests requiring external systems.
