# Test Matrix

Last run: 2026-02-15 (local `unittest`)

## Scope coverage

| Area | File(s) | What is covered | Failure/edge focus |
|---|---|---|---|
| Whitespace v1 scoring | `tests/test_whitespace_v1.py`, `tests/test_whitespace_v1_edges.py` | Weighted score math, normalization, priority mapping | Out-of-range, NaN/Inf rejection, threshold boundaries (0.34/0.67) |
| API ingest routes | `tests/test_api_routes.py`, `tests/test_api_routes_contract.py` | `/ingest/literature`, `/ingest/prior-art` response shape and defaults | Empty strings, missing fields, `max_results` bounds (0 and 101) |
| API analysis routes | `tests/test_api_routes.py`, `tests/test_api_routes_contract.py` | `/analysis/whitespace`, `/opportunities/mock`, `/health` | Validation 422s, boundary-accepted payloads |
| Ingestion OpenAlex contract | `tests/test_openalex_ingestion_contract.py` | `normalize_work`, `list_works`, `iter_works` behavior | Invalid JSON, malformed payload shape, required fields, invalid page size, max-results truncation |

## Execution result

- Command: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`
- Result: **28 passed, 0 failed**

## Notes

- API tests assert contract-level behavior (status codes + response keys), not implementation internals.
- OpenAlex tests are network-isolated via `unittest.mock.patch` on `urlopen`.
