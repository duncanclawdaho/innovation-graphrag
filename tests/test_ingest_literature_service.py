import unittest
from unittest.mock import patch

from innovation_graphrag.api.models import LiteratureIngestRequest
from innovation_graphrag.api.services import ingest_literature_service


class TestIngestLiteratureService(unittest.TestCase):
    @patch("innovation_graphrag.api.services.OpenAlexClient")
    def test_ingest_literature_calls_openalex_and_returns_accepted(self, mock_openalex_client) -> None:
        mock_client = mock_openalex_client.return_value
        mock_client.iter_works.return_value = [object(), object(), object()]

        payload = LiteratureIngestRequest(query="solid-state battery", max_results=3)
        response = ingest_literature_service(payload)

        self.assertEqual(response.source_type, "literature")
        self.assertEqual(response.status, "accepted")
        self.assertEqual(response.ingested_count, 3)
        mock_client.iter_works.assert_called_once_with(
            filter_expr="default.search:solid-state battery",
            per_page=3,
            max_results=3,
            select_fields=[
                "id",
                "display_name",
                "doi",
                "publication_year",
                "cited_by_count",
                "type",
            ],
        )

    @patch("innovation_graphrag.api.services.OpenAlexClient")
    def test_ingest_literature_returns_failed_when_openalex_errors_immediately(
        self,
        mock_openalex_client,
    ) -> None:
        mock_client = mock_openalex_client.return_value
        mock_client.iter_works.side_effect = RuntimeError("openalex down")

        payload = LiteratureIngestRequest(query="graph rag", max_results=5)
        response = ingest_literature_service(payload)

        self.assertEqual(response.source_type, "literature")
        self.assertEqual(response.status, "failed")
        self.assertEqual(response.ingested_count, 0)

    @patch("innovation_graphrag.api.services.OpenAlexClient")
    def test_ingest_literature_returns_partial_when_error_after_some_results(
        self,
        mock_openalex_client,
    ) -> None:
        def broken_iter():
            yield object()
            raise RuntimeError("transient page error")

        mock_client = mock_openalex_client.return_value
        mock_client.iter_works.return_value = broken_iter()

        payload = LiteratureIngestRequest(query="ai", max_results=5)
        response = ingest_literature_service(payload)

        self.assertEqual(response.source_type, "literature")
        self.assertEqual(response.status, "partial")
        self.assertEqual(response.ingested_count, 1)


if __name__ == "__main__":
    unittest.main()
