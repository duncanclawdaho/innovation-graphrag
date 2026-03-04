import unittest
from unittest.mock import MagicMock, patch

from innovation_graphrag.ingestion.arxiv import (
    ArxivClient,
    ArxivWork,
    ArxivAuthor,
)
from innovation_graphrag.ingestion.parsers import ArxivParser
from innovation_graphrag.ingestion.models import CanonicalDocument


class TestArxivClient(unittest.TestCase):
    @patch("innovation_graphrag.ingestion.arxiv.urllib.request.urlopen")
    def test_search_success(self, mock_urlopen):
        # Mock XML response
        mock_xml = """
        <feed xmlns="http://www.w3.org/2005/Atom">
            <entry>
                <id>http://arxiv.org/abs/2101.12345</id>
                <title>Test Arxiv Paper</title>
                <summary>Abstract text.</summary>
                <published>2021-01-01T00:00:00Z</published>
                <updated>2021-01-02T00:00:00Z</updated>
                <author><name>Alice</name></author>
                <link title="pdf" href="http://arxiv.org/pdf/2101.12345v1" rel="related" type="application/pdf"/>
            </entry>
        </feed>
        """
        
        # Configure mock
        mock_response = MagicMock()
        mock_response.read.return_value = mock_xml.encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_response

        client = ArxivClient()
        results = client.search("test query")

        self.assertEqual(len(results), 1)
        work = results[0]
        self.assertIsInstance(work, ArxivWork)
        self.assertEqual(work.id, "http://arxiv.org/abs/2101.12345")
        self.assertEqual(work.title, "Test Arxiv Paper")
        self.assertEqual(len(work.authors), 1)
        self.assertEqual(work.authors[0].name, "Alice")
        self.assertEqual(work.pdf_url, "http://arxiv.org/pdf/2101.12345v1")


class TestArxivParser(unittest.TestCase):
    def test_parse_valid_work(self):
        work = ArxivWork(
            id="http://arxiv.org/abs/2101.12345v1",
            title="Arxiv Logic",
            summary="We propose a parser.",
            published="2021-01-15T12:00:00Z",
            updated="2021-01-16T12:00:00Z",
            authors=[ArxivAuthor(name="Bob")],
            doi="10.1000/xyz",
            categories=["cs.AI"]
        )
        
        parser = ArxivParser()
        doc = parser.parse(work)

        self.assertIsInstance(doc, CanonicalDocument)
        self.assertEqual(doc.doc_id, "paper:arxiv:2101.12345v1")
        self.assertEqual(doc.title, "Arxiv Logic")
        self.assertEqual(doc.abstract, "We propose a parser.")
        self.assertEqual(doc.identifiers.doi, "10.1000/xyz")
        
        # Check authors
        self.assertEqual(len(doc.authors), 1)
        self.assertEqual(doc.authors[0].name, "Bob")
        self.assertEqual(doc.authors[0].id, "arxiv:author:Bob")

        # Check concepts
        self.assertEqual(len(doc.concepts), 1)
        self.assertEqual(doc.concepts[0].display_name, "cs.AI")

    def test_parse_minimal_work(self):
        work = ArxivWork(
            id="minimal",
            title="Minimal",
            summary="",
            published="",
            updated="",
        )
        
        parser = ArxivParser()
        doc = parser.parse(work)

        self.assertEqual(doc.doc_id, "paper:arxiv:minimal")
        self.assertEqual(doc.title, "Minimal")
        self.assertEqual(doc.abstract, "")
        self.assertEqual(len(doc.authors), 0)
