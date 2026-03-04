import unittest
from unittest.mock import patch
import unittest.mock

from fastapi.testclient import TestClient

from innovation_graphrag.api.app import app


class TestApiRoutesContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    @patch("innovation_graphrag.api.app._tcp_check")
    def test_health_route_neo4j_down(self, mock_tcp_check) -> None:
        mock_tcp_check.return_value = False
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])  # Should still be OK due to SQLite fallback
        self.assertFalse(body["services"]["neo4j"]["ok"])
        self.assertTrue(body["services"]["sqlite"]["ok"])
        self.assertTrue(body["services"]["sqlite"]["fallback"])

    @patch("innovation_graphrag.api.app._tcp_check")
    def test_health_route_neo4j_up(self, mock_tcp_check) -> None:
        mock_tcp_check.return_value = True
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["services"]["neo4j"]["ok"])
        self.assertFalse(body["services"]["sqlite"]["fallback"])

    def test_stats_route(self) -> None:
        response = self.client.get("/stats")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("documents", body)
        self.assertIn("authors", body)
        self.assertIn("concepts", body)

    @patch("innovation_graphrag.api.services.OpenAlexClient")
    def test_ingest_literature_defaults_max_results(self, mock_openalex_client) -> None:
        mock_work = unittest.mock.MagicMock()
        mock_work.id = "W1"
        mock_work.title = "T1"
        mock_work.abstract_inverted_index = None
        mock_work.authorships = []
        mock_work.concepts = []
        mock_work.publication_year = 2024
        mock_work.doi = None

        mock_openalex_client.return_value.iter_works.return_value = [mock_work] * 10
        response = self.client.post("/ingest/literature", json={"query": "graph rag"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ingested_count"], 10)

    def test_ingest_literature_rejects_empty_query(self) -> None:
        response = self.client.post("/ingest/literature", json={"query": "", "max_results": 5})
        self.assertEqual(response.status_code, 422)

    def test_ingest_prior_art_rejects_out_of_range_max_results(self) -> None:
        too_low = self.client.post(
            "/ingest/prior-art",
            json={"technology_area": "battery", "max_results": 0},
        )
        too_high = self.client.post(
            "/ingest/prior-art",
            json={"technology_area": "battery", "max_results": 101},
        )
        self.assertEqual(too_low.status_code, 422)
        self.assertEqual(too_high.status_code, 422)

    def test_analysis_whitespace_accepts_boundary_values(self) -> None:
        response = self.client.post(
            "/analysis/whitespace",
            json={
                "science_momentum": 0.0,
                "patent_crowding": 1.0,
                "translation_gap": 0.0,
                "feasibility": 1.0,
                "risk": 0.0,
            },
        )
        self.assertEqual(response.status_code, 200)

    def test_analysis_whitespace_rejects_missing_field(self) -> None:
        response = self.client.post(
            "/analysis/whitespace",
            json={
                "science_momentum": 0.7,
                "patent_crowding": 0.2,
                "translation_gap": 0.6,
                "feasibility": 0.5,
            },
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
