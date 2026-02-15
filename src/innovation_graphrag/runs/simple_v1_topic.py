from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
import json
import subprocess
import uuid

from innovation_graphrag.analysis.whitespace_v1 import WhitespaceV1Input, score_whitespace_v1
from innovation_graphrag.ingestion.openalex import OpenAlexClient, OpenAlexWork
from innovation_graphrag.ingestion.parsers import OpenAlexWorkParser, PriorArtPatentParser
from innovation_graphrag.ingestion.pipeline import run_parse_pipeline
from innovation_graphrag.storage.adapters import InMemoryDocumentStore


TOPIC = "solid-state battery electrolytes"


@dataclass(frozen=True)
class TopicRunResult:
    run_id: str
    topic: str
    papers_count: int
    patents_count: int
    science_momentum: float
    patent_crowding: float
    translation_gap: float
    feasibility: float
    risk: float
    whitespace_raw: float
    whitespace_normalized: float
    whitespace_priority: str
    artifacts_dir: str


def _topic_slug(topic: str) -> str:
    return "-".join(topic.lower().split())


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def fetch_openalex_literature(topic: str, max_results: int = 12) -> list[OpenAlexWork]:
    client = OpenAlexClient()
    return list(
        client.iter_works(
            filter_expr=f"title.search:{topic}",
            per_page=min(max_results, 25),
            max_results=max_results,
            sort="cited_by_count:desc",
        )
    )


def prior_art_stub_records(topic: str) -> list[dict[str, Any]]:
    return [
        {
            "publication_number": "US20230210001A1",
            "title": "Sulfide solid electrolyte composition for lithium batteries",
            "claim_text": "A sulfide-based solid electrolyte comprising Li, P, and S with conductivity above 1 mS/cm.",
            "abstract": f"Solid electrolyte formulation for {topic}.",
            "pub_date": "2023-07-06",
            "language": "en",
        },
        {
            "publication_number": "WO2023187654A1",
            "title": "Garnet-type oxide electrolyte and interfacial stabilization",
            "claim_text": "A garnet oxide electrolyte layer with dopant concentration between 0.1 and 5 mol%.",
            "abstract": f"Interface stabilization in {topic} cells.",
            "pub_date": "2023-10-05",
            "language": "en",
        },
        {
            "publication_number": "EP4211009A1",
            "title": "Polymer-ceramic composite separator-electrolyte",
            "claim_text": "A composite membrane containing polymer host and ceramic filler with ionic conductivity at room temperature.",
            "abstract": f"Composite membrane relevant to {topic}.",
            "pub_date": "2024-01-17",
            "language": "en",
        },
        {
            "publication_number": "US20240155678A1",
            "title": "Halide electrolyte processing for moisture-stable solid-state cells",
            "claim_text": "A halide electrolyte powder treatment reducing hydrolysis by at least 20%.",
            "abstract": f"Moisture stability methods for {topic}.",
            "pub_date": "2024-05-09",
            "language": "en",
        },
    ]


def derive_signals(papers: list[OpenAlexWork], patents_count: int) -> WhitespaceV1Input:
    avg_citations = sum(w.cited_by_count for w in papers) / max(len(papers), 1)
    science_momentum = min(1.0, round(avg_citations / 100.0, 4))
    patent_crowding = min(1.0, round(patents_count / 12.0, 4))
    translation_gap = round(max(0.0, min(1.0, (len(papers) - patents_count) / max(len(papers), 1))), 4)
    feasibility = 0.62
    risk = 0.35
    return WhitespaceV1Input(
        science_momentum=science_momentum,
        patent_crowding=patent_crowding,
        translation_gap=translation_gap,
        feasibility=feasibility,
        risk=risk,
    )


def _psql_exec(sql: str) -> None:
    subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "postgres",
            "env",
            "PGPASSWORD=innovation_dev_password",
            "psql",
            "-U",
            "innovation",
            "-d",
            "innovation",
            "-v",
            "ON_ERROR_STOP=1",
            "-q",
        ],
        input=sql,
        text=True,
        check=True,
    )


def _cypher_exec(cypher: str) -> None:
    subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "neo4j",
            "cypher-shell",
            "-a",
            "bolt://localhost:7687",
            "-u",
            "neo4j",
            "-p",
            "neo4j_dev_password",
        ],
        input=cypher,
        text=True,
        check=True,
    )


def _sql_escape(value: str) -> str:
    return value.replace("'", "''")


def persist_postgres(run_id: str, topic: str, documents: list[dict[str, Any]], provenance: list[dict[str, Any]], score_payload: dict[str, Any]) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS topic_runs (
          run_id TEXT PRIMARY KEY,
          topic TEXT NOT NULL,
          score_payload JSONB NOT NULL,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS canonical_documents (
          doc_id TEXT PRIMARY KEY,
          run_id TEXT NOT NULL,
          doc_type TEXT NOT NULL,
          title TEXT NOT NULL,
          pub_date DATE NOT NULL,
          source TEXT NOT NULL,
          payload JSONB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS provenance_events (
          id BIGSERIAL PRIMARY KEY,
          run_id TEXT NOT NULL,
          source_name TEXT NOT NULL,
          source_uri TEXT NOT NULL,
          license TEXT NOT NULL,
          retrieved_at TIMESTAMPTZ NOT NULL,
          payload JSONB NOT NULL
        );
        """,
        f"INSERT INTO topic_runs(run_id, topic, score_payload) VALUES ('{_sql_escape(run_id)}', '{_sql_escape(topic)}', '{json.dumps(score_payload)}'::jsonb) ON CONFLICT (run_id) DO UPDATE SET score_payload=EXCLUDED.score_payload;",
    ]

    for doc in documents:
        payload_json = json.dumps(doc)
        statements.append(
            "INSERT INTO canonical_documents(doc_id, run_id, doc_type, title, pub_date, source, payload) "
            f"VALUES ('{_sql_escape(doc['doc_id'])}', '{_sql_escape(run_id)}', '{_sql_escape(doc['doc_type'])}', '{_sql_escape(doc['title'])}', '{_sql_escape(doc['pub_date'])}', '{_sql_escape(doc['source'])}', '{payload_json}'::jsonb) "
            "ON CONFLICT (doc_id) DO UPDATE SET run_id=EXCLUDED.run_id, title=EXCLUDED.title, payload=EXCLUDED.payload;"
        )

    for event in provenance:
        payload_json = json.dumps(event)
        statements.append(
            "INSERT INTO provenance_events(run_id, source_name, source_uri, license, retrieved_at, payload) "
            f"VALUES ('{_sql_escape(run_id)}', '{_sql_escape(event['source_name'])}', '{_sql_escape(event['source_uri'])}', '{_sql_escape(event['license'])}', '{_sql_escape(event['retrieved_at'])}', '{payload_json}'::jsonb);"
        )

    _psql_exec("\n".join(statements))


def persist_neo4j(run_id: str, topic: str, documents: list[dict[str, Any]], score_payload: dict[str, Any]) -> None:
    lines = [
        "MERGE (t:Topic {name: $topic})",
        "MERGE (r:Run {id: $run_id})",
        "SET r.score_json = $score_json, r.updated_at = datetime()",
        "MERGE (t)-[:HAS_RUN]->(r)",
    ]

    for i, doc in enumerate(documents):
        label = "Paper" if doc["doc_type"] == "paper" else "Patent"
        var = f"d{i}"
        lines.extend(
            [
                f"MERGE ({var}:{label} {{doc_id: '{doc['doc_id']}'}})",
                f"SET {var}.title = '{_sql_escape(doc['title'])}', {var}.pub_date = '{doc['pub_date']}', {var}.source = '{doc['source']}'",
                f"MERGE (r)-[:HAS_DOCUMENT]->({var})",
            ]
        )

    cypher = "\n".join(
        [
            ":param topic => '" + _sql_escape(topic) + "';",
            ":param run_id => '" + _sql_escape(run_id) + "';",
            ":param score_json => '" + _sql_escape(json.dumps(score_payload)) + "';",
            *lines,
        ]
    )
    _cypher_exec(cypher)


def execute_simple_topic_run(topic: str = TOPIC, max_literature: int = 12, artifacts_root: str = "artifacts") -> TopicRunResult:
    papers = fetch_openalex_literature(topic, max_results=max_literature)
    patents = prior_art_stub_records(topic)

    paper_result = run_parse_pipeline(
        raw_records=papers,
        parser=OpenAlexWorkParser(),
        upsert_adapter=InMemoryDocumentStore(),
    )
    patent_result = run_parse_pipeline(
        raw_records=patents,
        parser=PriorArtPatentParser(),
        upsert_adapter=InMemoryDocumentStore(),
    )

    signals = derive_signals(papers, patents_count=len(patents))
    score = score_whitespace_v1(signals)

    run_id = f"simple-v1-{_topic_slug(topic)}-{uuid.uuid4().hex[:10]}"
    artifacts_dir = Path(artifacts_root) / run_id
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    docs = [d.to_dict() for d in paper_result.documents] + [d.to_dict() for d in patent_result.documents]
    provenance = [paper_result.provenance_event.to_dict(), patent_result.provenance_event.to_dict()]

    score_payload = {
        "signals": asdict(signals),
        "result": {
            "raw_score": score.raw_score,
            "normalized_score": score.normalized_score,
            "priority": score.priority,
        },
        "computed_at": _now_iso(),
    }

    persist_postgres(run_id, topic, docs, provenance, score_payload)
    persist_neo4j(run_id, topic, docs, score_payload)

    run_payload = {
        "run_id": run_id,
        "topic": topic,
        "documents": docs,
        "provenance": provenance,
        "score_payload": score_payload,
    }
    (artifacts_dir / "run_payload.json").write_text(json.dumps(run_payload, indent=2), encoding="utf-8")

    return TopicRunResult(
        run_id=run_id,
        topic=topic,
        papers_count=len(paper_result.documents),
        patents_count=len(patent_result.documents),
        science_momentum=signals.science_momentum,
        patent_crowding=signals.patent_crowding,
        translation_gap=signals.translation_gap,
        feasibility=signals.feasibility,
        risk=signals.risk,
        whitespace_raw=score.raw_score,
        whitespace_normalized=score.normalized_score,
        whitespace_priority=score.priority,
        artifacts_dir=str(artifacts_dir),
    )
