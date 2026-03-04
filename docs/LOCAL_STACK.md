# Local Unified Stack (Docker Compose)

This repo ships a deterministic local stack in a **single `docker compose` file**:

- **Postgres** (`postgres:16.8-alpine`)
- **Neo4j** (`neo4j:5.26.0` with APOC plugin)
- **API** (built from local `Dockerfile`)
- **Qdrant** (`qdrant/qdrant:v1.12.6`) is optional via profile

## 1) First-time setup

```bash
cp .env.example .env
```

Defaults are ready for local use.

## 2) Start stack (one command)

```bash
docker compose up -d
```

Optional with Qdrant:

```bash
docker compose --profile qdrant up -d
```

## 3) Validate stack

```bash
bash scripts/check_stack.sh
```

The check script validates:
- Docker health for `postgres`, `neo4j`, `api`
- API `/health` response reports `"ok": true`
- SQL query against Postgres (`SELECT 1`)
- Cypher query against Neo4j (`RETURN 1`)
- Qdrant `/healthz` when Qdrant is running

## 4) Endpoints and credentials

### API
- Base URL: `http://localhost:${API_PORT}` (default `8000`)
- Health: `GET /health`
- Swagger: `/docs`

### Postgres
- Host: `localhost`
- Port: `${POSTGRES_PORT}` (default `5432`)
- DB/User/Password from `.env`

### Neo4j
- Browser UI: `http://localhost:${NEO4J_HTTP_PORT}` (default `7474`)
- Bolt: `bolt://localhost:${NEO4J_BOLT_PORT}` (default `7687`)
- User/Password from `.env`

### Qdrant (optional)
- HTTP: `http://localhost:${QDRANT_PORT}` (default `6333`)
- gRPC: `localhost:${QDRANT_GRPC_PORT}` (default `6334`)

## 5) Troubleshooting

- **A container is unhealthy**
  ```bash
  docker compose ps
  docker compose logs --tail=200 postgres neo4j api
  ```
- **Need a clean reset (destructive)**
  ```bash
  docker compose down -v
  docker compose up -d --build
  ```
- **Port collision**: change conflicting ports in `.env`, then restart.
- **API cannot reach DB/Neo4j**: ensure `POSTGRES_HOST=postgres` and `NEO4J_HOST=neo4j` are set in the API service (already configured in compose).
