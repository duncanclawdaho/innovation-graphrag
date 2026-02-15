import json
import unittest
from unittest.mock import patch

from innovation_graphrag.ingestion.openalex import OpenAlexWork
from innovation_graphrag.runs.simple_v1_topic import (
    derive_signals,
    persist_neo4j,
    persist_postgres,
    prior_art_stub_records,
)


class TestSimpleV1TopicFlow(unittest.TestCase):
    def test_prior_art_stub_is_deterministic(self) -> None:
        records = prior_art_stub_records("solid-state battery electrolytes")
        self.assertEqual(len(records), 4)
        self.assertEqual(records[0]["publication_number"], "US20230210001A1")

    def test_signal_derivation_is_deterministic(self) -> None:
        papers = [
            OpenAlexWork(
                id="https://openalex.org/W1",
                title="A",
                doi=None,
                publication_year=2024,
                cited_by_count=120,
                work_type="article",
            ),
            OpenAlexWork(
                id="https://openalex.org/W2",
                title="B",
                doi=None,
                publication_year=2023,
                cited_by_count=80,
                work_type="article",
            ),
        ]
        signals = derive_signals(papers, patents_count=4)
        self.assertEqual(signals.science_momentum, 1.0)
        self.assertAlmostEqual(signals.patent_crowding, 0.3333)
        self.assertEqual(signals.translation_gap, 0.0)

    @patch("innovation_graphrag.runs.simple_v1_topic._psql_exec")
    def test_postgres_persist_generates_expected_sql(self, mock_psql_exec) -> None:
        persist_postgres(
            run_id="run-1",
            topic="solid-state battery electrolytes",
            documents=[
                {
                    "doc_id": "paper:openalex:w1",
                    "doc_type": "paper",
                    "title": "Example",
                    "pub_date": "2024-01-01",
                    "source": "openalex",
                }
            ],
            provenance=[
                {
                    "source_name": "openalex",
                    "source_uri": "https://api.openalex.org/works",
                    "license": "CC0",
                    "retrieved_at": "2026-01-01T00:00:00+00:00",
                }
            ],
            score_payload={"result": {"normalized_score": 0.5}},
        )
        sql = mock_psql_exec.call_args.args[0]
        self.assertIn("CREATE TABLE IF NOT EXISTS topic_runs", sql)
        self.assertIn("INSERT INTO canonical_documents", sql)
        self.assertIn("run-1", sql)

    @patch("innovation_graphrag.runs.simple_v1_topic._cypher_exec")
    def test_neo4j_persist_generates_expected_cypher(self, mock_cypher_exec) -> None:
        persist_neo4j(
            run_id="run-2",
            topic="solid-state battery electrolytes",
            documents=[
                {
                    "doc_id": "patent:us1",
                    "doc_type": "patent",
                    "title": "Patent Example",
                    "pub_date": "2024-01-01",
                    "source": "prior-art",
                }
            ],
            score_payload={"result": {"normalized_score": 0.4}},
        )
        cypher = mock_cypher_exec.call_args.args[0]
        self.assertIn("MERGE (t:Topic", cypher)
        self.assertIn("MERGE (d0:Patent", cypher)
        self.assertIn("run-2", cypher)


if __name__ == "__main__":
    unittest.main()
