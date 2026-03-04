#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f .env ]]; then
  # shellcheck disable=SC1091
  source .env
else
  # shellcheck disable=SC1091
  source .env.example
fi

POSTGRES_DB="${POSTGRES_DB:-innovation}"
POSTGRES_USER="${POSTGRES_USER:-innovation}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-innovation_dev_password}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"

NEO4J_USER="${NEO4J_USER:-neo4j}"
NEO4J_PASSWORD="${NEO4J_PASSWORD:-neo4j_dev_password}"
NEO4J_HTTP_PORT="${NEO4J_HTTP_PORT:-7474}"

API_PORT="${API_PORT:-8000}"
QDRANT_PORT="${QDRANT_PORT:-6333}"

pass() { echo "✅ $*"; }
fail() { echo "❌ $*"; exit 1; }

echo "Checking Docker services..."
docker compose ps >/dev/null || fail "docker compose is not available or not running in this directory"

for svc in postgres neo4j api; do
  status="$(docker compose ps --format json "$svc" | sed -n '1p' | grep -o '"Health":"[^"]*"' | cut -d '"' -f4 || true)"
  if [[ "$status" != "healthy" ]]; then
    fail "$svc is not healthy (current: ${status:-unknown}). Run: docker compose logs $svc"
  fi
  pass "$svc container health is healthy"
done

if docker compose ps --services --filter status=running | grep -qx qdrant; then
  status="$(docker compose ps --format json qdrant | sed -n '1p' | grep -o '"Health":"[^"]*"' | cut -d '"' -f4 || true)"
  [[ "$status" == "healthy" ]] || fail "qdrant is running but not healthy (current: ${status:-unknown})"
  pass "qdrant container health is healthy"
fi

echo "Running API health check..."
health_json="$(curl -fsS "http://localhost:${API_PORT}/health")" || fail "API health endpoint check failed"
echo "$health_json" | grep -q '"ok":true' || fail "API /health returned not-ok payload: $health_json"
pass "API health endpoint check passed"

echo "Running Postgres query check..."
docker compose exec -T postgres env PGPASSWORD="$POSTGRES_PASSWORD" \
  psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c 'SELECT 1;' >/dev/null \
  || fail "Postgres query check failed"
pass "Postgres query check passed"

echo "Running Neo4j query check..."
docker compose exec -T neo4j \
  cypher-shell -a bolt://localhost:7687 -u "$NEO4J_USER" -p "$NEO4J_PASSWORD" 'RETURN 1;' >/dev/null \
  || fail "Neo4j query check failed"
pass "Neo4j query check passed"

if docker compose ps --services --filter status=running | grep -qx qdrant; then
  echo "Running Qdrant API check..."
  curl -fsS "http://localhost:${QDRANT_PORT}/healthz" >/dev/null || fail "Qdrant API check failed"
  pass "Qdrant API check passed"
fi

pass "Unified local stack checks completed"
