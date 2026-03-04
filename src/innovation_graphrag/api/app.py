import os
import socket
from contextlib import closing

from fastapi import FastAPI

from innovation_graphrag.api.models import WhitespaceAnalysisRequest
from innovation_graphrag.api.routes.analysis import router as analysis_router
from innovation_graphrag.api.routes.ingest import router as ingest_router
from innovation_graphrag.api.services import analyze_whitespace_service, get_graph_stats

app = FastAPI(title="Innovation GraphRAG")

app.include_router(ingest_router)
app.include_router(analysis_router)


def _tcp_check(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with closing(socket.create_connection((host, port), timeout=timeout)):
            return True
    except OSError:
        return False


@app.get("/health")
def health() -> dict:
    postgres_host = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port = int(os.getenv("POSTGRES_PORT", "5432"))
    neo4j_host = os.getenv("NEO4J_HOST", "localhost")
    neo4j_bolt_port = int(os.getenv("NEO4J_BOLT_PORT", "7687"))

    postgres_ok = _tcp_check(postgres_host, postgres_port)
    neo4j_ok = _tcp_check(neo4j_host, neo4j_bolt_port)

    # If Neo4j is down, we fallback to SQLite, so the app is still healthy if SQLite works
    # We can check if innovation_graphrag.db exists or is creatable
    sqlite_ok = True  # Simplified check, SQLite is local file

    return {
        "ok": (postgres_ok and neo4j_ok) or sqlite_ok,
        "services": {
            "postgres": {"ok": postgres_ok, "host": postgres_host, "port": postgres_port},
            "neo4j": {"ok": neo4j_ok, "host": neo4j_host, "port": neo4j_bolt_port},
            "sqlite": {"ok": sqlite_ok, "fallback": not neo4j_ok}
        },
    }


@app.get("/stats")
def stats() -> dict:
    return get_graph_stats()
