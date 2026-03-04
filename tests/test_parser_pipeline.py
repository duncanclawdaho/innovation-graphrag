import unittest
from datetime import datetime

from innovation_graphrag.ingestion.openalex import OpenAlexWork
from innovation_graphrag.ingestion.parsers import OpenAlexWorkParser
from innovation_graphrag.ingestion.pipeline import run_parse_pipeline
from innovation_graphrag.storage.adapters import InMemoryDocumentStore


class TestParserPipeline(unittest.TestCase):
    def test_openalex_parser_builds_canonical_payload(self) -> None:
        parser = OpenAlexWorkParser()
        work = OpenAlexWork(
            id="https://openalex.org/W2741809807",
            title="Solid-state lithium batteries",
            doi="https://doi.org/10.1000/ABC.123",
            publication_year=2022,
            cited_by_count=42,
            work_type="article",
        )

        payload = parser.parse(work).to_dict()

        self.assertEqual(payload["doc_type"], "paper")
        self.assertEqual(payload["doc_id"], "paper:openalex:w2741809807")
        self.assertEqual(payload["identifiers"]["doi"], "10.1000/abc.123")
        self.assertEqual(payload["pub_date"], "2022-01-01")
        self.assertGreaterEqual(len(payload["sections"]), 1)

    def test_pipeline_emits_provenance_event_per_run(self) -> None:
        parser = OpenAlexWorkParser()
        store = InMemoryDocumentStore()
        work = OpenAlexWork(
            id="https://openalex.org/W1",
            title="A",
            doi=None,
            publication_year=2020,
            cited_by_count=0,
            work_type="article",
        )

        result = run_parse_pipeline(raw_records=[work], parser=parser, upsert_adapter=store)
        provenance = result.provenance_event.to_dict()

        self.assertEqual(provenance["source_name"], "openalex")
        self.assertEqual(provenance["source_uri"], "https://api.openalex.org/works")
        self.assertEqual(provenance["license"], "CC0")
        self.assertEqual(provenance["confidence"], 1.0)
        self.assertIsNotNone(datetime.fromisoformat(provenance["retrieved_at"]))

    def test_pipeline_upsert_replaces_duplicate_doc_id(self) -> None:
        parser = OpenAlexWorkParser()
        store = InMemoryDocumentStore()

        run_parse_pipeline(
            raw_records=[
                OpenAlexWork(
                    id="https://openalex.org/W1",
                    title="Original title",
                    doi=None,
                    publication_year=2020,
                    cited_by_count=0,
                    work_type="article",
                )
            ],
            parser=parser,
            upsert_adapter=store,
        )

        run_parse_pipeline(
            raw_records=[
                OpenAlexWork(
                    id="https://openalex.org/W1",
                    title="Updated title",
                    doi=None,
                    publication_year=2020,
                    cited_by_count=0,
                    work_type="article",
                )
            ],
            parser=parser,
            upsert_adapter=store,
        )

        self.assertEqual(store.count(), 1)
        self.assertEqual(store.documents["paper:openalex:w1"].title, "Updated title")


if __name__ == "__main__":
    unittest.main()
