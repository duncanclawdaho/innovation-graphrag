import unittest
from unittest.mock import patch
import unittest.mock

from fastapi.testclient import TestClient

from innovation_graphrag.api.app import app


class TestApiRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    @patch("innovation_graphrag.api.services.OpenAlexClient")
    def test_ingest_literature_route_shape(self, mock_openalex_client) -> None:
        mock_work = unittest.mock.MagicMock()
        mock_work.id = "W1"
        mock_work.title = "T1"
        mock_work.abstract_inverted_index = None
        mock_work.authorships = []
        mock_work.concepts = []
        mock_work.publication_year = 2024
        mock_work.doi = None
        
        mock_openalex_client.return_value.iter_works.return_value = [mock_work] * 5
        response = self.client.post(
            "/ingest/literature",
            json={"query": "solid-state battery", "max_results": 5},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_type"], "literature:openalex")
        self.assertEqual(body["status"], "accepted")
        self.assertIn("ingested_count", body)

    def test_ingest_prior_art_route_shape(self) -> None:
        response = self.client.post(
            "/ingest/prior-art",
            json={"technology_area": "battery", "assignee": "Acme", "max_results": 3},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_type"], "prior-art")
        self.assertEqual(body["status"], "accepted")
        self.assertIn("ingested_count", body)

    def test_analysis_whitespace_route_shape(self) -> None:
        response = self.client.post(
            "/analysis/whitespace",
            json={
                "science_momentum": 0.7,
                "patent_crowding": 0.2,
                "translation_gap": 0.6,
                "feasibility": 0.5,
                "risk": 0.2,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("whitespace_score", body)
        self.assertIn("priority", body)

    def test_analysis_whitespace_validation(self) -> None:
        response = self.client.post(
            "/analysis/whitespace",
            json={
                "science_momentum": 1.2,
                "patent_crowding": 0.2,
                "translation_gap": 0.6,
                "feasibility": 0.5,
                "risk": 0.2,
            },
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
