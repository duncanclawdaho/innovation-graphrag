import unittest
from unittest.mock import MagicMock, patch

from innovation_graphrag.ingestion.semanticscholar import (
    SemanticScholarClient,
    SemanticScholarWork,
    SemanticScholarAuthor,
)
from innovation_graphrag.ingestion.parsers import SemanticScholarParser
from innovation_graphrag.ingestion.models import CanonicalDocument


class TestSemanticScholarClient(unittest.TestCase):
    @patch("innovation_graphrag.ingestion.semanticscholar.urlopen")
    def test_search_papers_success(self, mock_urlopen):
        # Mock API response
        mock_response_json = {
            "data": [
                {
                    "paperId": "12345",
                    "title": "Test Paper",
                    "abstract": "Abstract text",
                    "year": 2023,
                    "citationCount": 10,
                    "authors": [{"authorId": "a1", "name": "Alice"}],
                    "url": "http://example.com",
                    "externalIds": {"DOI": "10.1234/5678"}
                }
            ]
        }
        
        # Configure mock
        mock_read = MagicMock()
        mock_read.read.return_value = str(mock_response_json).replace("'", '"').encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_read

        client = SemanticScholarClient()
        results = client.search_papers("test query")

        self.assertEqual(len(results), 1)
        work = results[0]
        self.assertIsInstance(work, SemanticScholarWork)
        self.assertEqual(work.paperId, "12345")
        self.assertEqual(work.title, "Test Paper")
        self.assertEqual(work.citationCount, 10)
        self.assertEqual(len(work.authors), 1)
        self.assertEqual(work.authors[0].name, "Alice")
        self.assertEqual(work.doi, "10.1234/5678")


class TestSemanticScholarParser(unittest.TestCase):
    def test_parse_valid_work(self):
        work = SemanticScholarWork(
            paperId="abc-123",
            title="Parsing Logic",
            abstract="We propose a parser.",
            year=2024,
            citationCount=5,
            fieldsOfStudy=["Computer Science"],
            authors=[SemanticScholarAuthor(authorId="auth1", name="Bob Builder")],
            url="http://s2.org/paper",
            doi="10.1000/xyz"
        )
        
        parser = SemanticScholarParser()
        doc = parser.parse(work)

        self.assertIsInstance(doc, CanonicalDocument)
        self.assertEqual(doc.doc_id, "paper:s2:abc-123")
        self.assertEqual(doc.title, "Parsing Logic")
        self.assertEqual(doc.abstract, "We propose a parser.")
        self.assertEqual(doc.identifiers.doi, "10.1000/xyz")
        
        # Check authors
        self.assertEqual(len(doc.authors), 1)
        self.assertEqual(doc.authors[0].name, "Bob Builder")
        self.assertEqual(doc.authors[0].id, "s2:auth1")

    def test_parse_minimal_work(self):
        work = SemanticScholarWork(
            paperId="minimal",
            title="Minimal",
            abstract=None,
            year=None,
            citationCount=0,
            fieldsOfStudy=None,
            authors=[],
            url=None,
            doi=None
        )
        
        parser = SemanticScholarParser()
        doc = parser.parse(work)

        self.assertEqual(doc.doc_id, "paper:s2:minimal")
        self.assertEqual(doc.title, "Minimal")
        self.assertEqual(doc.abstract, "")
        self.assertEqual(doc.identifiers.doi, None)
        self.assertEqual(len(doc.authors), 0)
