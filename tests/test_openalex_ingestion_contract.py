import unittest
from unittest.mock import MagicMock, patch

from innovation_graphrag.ingestion.openalex import (
    OpenAlexClient,
    OpenAlexError,
    OpenAlexWorksPage,
    normalize_work,
)


class TestOpenAlexIngestionContract(unittest.TestCase):
    def test_normalize_work_extracts_expected_fields(self) -> None:
        work = normalize_work(
            {
                "id": "https://openalex.org/W1",
                "display_name": "Test Work",
                "doi": "https://doi.org/10.1000/xyz",
                "publication_year": 2024,
                "cited_by_count": 12,
                "type": "article",
            }
        )
        self.assertEqual(work.id, "https://openalex.org/W1")
        self.assertEqual(work.title, "Test Work")
        self.assertEqual(work.publication_year, 2024)
        self.assertEqual(work.cited_by_count, 12)

    def test_normalize_work_requires_id_and_display_name(self) -> None:
        with self.assertRaises(OpenAlexError):
            normalize_work({"display_name": "Missing id"})
        with self.assertRaises(OpenAlexError):
            normalize_work({"id": "https://openalex.org/W2"})

    @patch("innovation_graphrag.ingestion.openalex.urlopen")
    def test_list_works_parses_results_and_cursor(self, mock_urlopen: MagicMock) -> None:
        response = MagicMock()
        response.read.return_value = (
            b'{"results":[{"id":"https://openalex.org/W1","display_name":"A"}],'
            b'"meta":{"next_cursor":"abc"}}'
        )
        mock_urlopen.return_value.__enter__.return_value = response

        client = OpenAlexClient(base_url="https://api.openalex.org")
        page = client.list_works(filter_expr="concepts.id:C123", per_page=1)

        self.assertEqual(len(page.works), 1)
        self.assertEqual(page.works[0].title, "A")
        self.assertEqual(page.next_cursor, "abc")

    @patch("innovation_graphrag.ingestion.openalex.urlopen")
    def test_list_works_rejects_non_list_results(self, mock_urlopen: MagicMock) -> None:
        response = MagicMock()
        response.read.return_value = b'{"results":{},"meta":{"next_cursor":null}}'
        mock_urlopen.return_value.__enter__.return_value = response

        client = OpenAlexClient()
        with self.assertRaises(OpenAlexError):
            client.list_works(filter_expr="concepts.id:C123")

    @patch("innovation_graphrag.ingestion.openalex.urlopen")
    def test_list_works_rejects_invalid_json(self, mock_urlopen: MagicMock) -> None:
        response = MagicMock()
        response.read.return_value = b'not-json'
        mock_urlopen.return_value.__enter__.return_value = response

        client = OpenAlexClient()
        with self.assertRaises(OpenAlexError):
            client.list_works(filter_expr="concepts.id:C123")

    def test_list_works_rejects_invalid_page_size(self) -> None:
        client = OpenAlexClient()
        with self.assertRaises(ValueError):
            client.list_works(filter_expr="concepts.id:C123", per_page=0)

    def test_iter_works_honors_max_results(self) -> None:
        client = OpenAlexClient()
        client.list_works = MagicMock(
            side_effect=[
                OpenAlexWorksPage(
                    works=[
                        normalize_work({"id": "https://openalex.org/W1", "display_name": "A"}),
                        normalize_work({"id": "https://openalex.org/W2", "display_name": "B"}),
                    ],
                    next_cursor="cursor-2",
                ),
                OpenAlexWorksPage(
                    works=[normalize_work({"id": "https://openalex.org/W3", "display_name": "C"})],
                    next_cursor=None,
                ),
            ]
        )

        works = list(client.iter_works(filter_expr="concepts.id:C123", max_results=2))
        self.assertEqual(len(works), 2)
        self.assertEqual([w.title for w in works], ["A", "B"])


if __name__ == "__main__":
    unittest.main()
