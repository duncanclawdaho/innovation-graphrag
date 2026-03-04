import unittest
from unittest.mock import MagicMock, patch

from innovation_graphrag.ingestion.crossref import (
    CrossrefClient,
    CrossrefWork,
    CrossrefAuthor,
)
from innovation_graphrag.ingestion.parsers import CrossrefParser
from innovation_graphrag.ingestion.models import CanonicalDocument


class TestCrossrefClient(unittest.TestCase):
    @patch("innovation_graphrag.ingestion.crossref.urlopen")
    def test_search_works_success(self, mock_urlopen):
        # Mock JSON response
        mock_response_json = {
            "message": {
                "items": [
                    {
                        "DOI": "10.1000/1",
                        "title": ["Test Crossref Paper"],
                        "container-title": ["Journal of Testing"],
                        "published": {"date-parts": [[2022, 5, 20]]},
                        "type": "journal-article",
                        "author": [
                            {"given": "Jane", "family": "Doe"}
                        ],
                        "subject": ["Computer Science", "Testing"]
                    }
                ]
            }
        }
        
        # Configure mock
        mock_read = MagicMock()
        mock_read.read.return_value = str(mock_response_json).replace("'", '"').encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_read

        client = CrossrefClient()
        results = client.search_works("test query")

        self.assertEqual(len(results), 1)
        work = results[0]
        self.assertIsInstance(work, CrossrefWork)
        self.assertEqual(work.doi, "10.1000/1")
        self.assertEqual(work.title, "Test Crossref Paper")
        self.assertEqual(work.container_title, "Journal of Testing")
        self.assertEqual(work.published_date, "2022-05-20")
        self.assertEqual(len(work.authors), 1)
        self.assertEqual(work.authors[0].name, "Jane Doe")
        self.assertEqual(work.subjects, ["Computer Science", "Testing"])


class TestCrossrefParser(unittest.TestCase):
    def test_parse_valid_work(self):
        work = CrossrefWork(
            doi="10.1234/crossref",
            title="Crossref Logic",
            container_title="Proceedings",
            published_date="2023-01-01",
            type="proceedings-article",
            authors=[CrossrefAuthor(given="John", family="Smith")],
            subjects=["Engineering"],
            abstract="<jats:p>Abstract here</jats:p>"
        )
        
        parser = CrossrefParser()
        doc = parser.parse(work)

        self.assertIsInstance(doc, CanonicalDocument)
        self.assertEqual(doc.doc_id, "paper:crossref:10.1234/crossref")
        self.assertEqual(doc.title, "Crossref Logic")
        self.assertEqual(doc.abstract, "<jats:p>Abstract here</jats:p>")
        self.assertEqual(doc.pub_date, "2023-01-01")
        self.assertEqual(doc.identifiers.doi, "10.1234/crossref")
        
        # Check authors
        self.assertEqual(len(doc.authors), 1)
        self.assertEqual(doc.authors[0].name, "John Smith")
        self.assertEqual(doc.authors[0].id, "crossref:author:john-smith")

        # Check concepts
        self.assertEqual(len(doc.concepts), 1)
        self.assertEqual(doc.concepts[0].id, "crossref:subject:engineering")

    def test_parse_minimal_work(self):
        work = CrossrefWork(
            doi="",
            title="Minimal",
            container_title=None,
            published_date=None,
            type="unknown"
        )
        
        parser = CrossrefParser()
        doc = parser.parse(work)

        self.assertTrue(doc.doc_id.startswith("paper:crossref:untitled-"))
        self.assertEqual(doc.title, "Minimal")
        self.assertEqual(doc.abstract, "")
        self.assertEqual(doc.pub_date, "1970-01-01") # Fallback
