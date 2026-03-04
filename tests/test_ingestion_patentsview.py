import unittest
from unittest.mock import MagicMock, patch

from innovation_graphrag.ingestion.patentsview import (
    PatentsViewClient,
    PatentsViewWork,
)
from innovation_graphrag.ingestion.parsers import PatentsViewParser
from innovation_graphrag.ingestion.models import CanonicalDocument


class TestPatentsViewClient(unittest.TestCase):
    @patch("innovation_graphrag.ingestion.patentsview.urlopen")
    def test_search_patents_success(self, mock_urlopen):
        # Mock JSON response
        mock_response_json = {
            "patents": [
                {
                    "patent_number": "10000000",
                    "patent_title": "Test Patent",
                    "patent_date": "2018-06-19",
                    "patent_abstract": "Abstract text",
                    "inventors": [
                        {"inventor_first_name": "Alice", "inventor_last_name": "Inventor"}
                    ],
                    "assignees": [
                        {"assignee_organization": "Mega Corp"}
                    ],
                    "cpcs": [
                        {"cpc_group_id": "G06N", "cpc_group_title": "Computer Systems"}
                    ]
                }
            ]
        }
        
        # Configure mock
        mock_read = MagicMock()
        mock_read.read.return_value = str(mock_response_json).replace("'", '"').encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_read

        client = PatentsViewClient()
        results = client.search_patents("test query")

        self.assertEqual(len(results), 1)
        work = results[0]
        self.assertIsInstance(work, PatentsViewWork)
        self.assertEqual(work.patent_number, "10000000")
        self.assertEqual(work.patent_title, "Test Patent")
        self.assertEqual(len(work.inventors), 1)
        self.assertEqual(work.inventors[0]["name"], "Alice Inventor")
        self.assertEqual(work.assignees[0]["name"], "Mega Corp")
        self.assertEqual(work.cpcs[0]["id"], "G06N")


class TestPatentsViewParser(unittest.TestCase):
    def test_parse_valid_work(self):
        work = PatentsViewWork(
            patent_number="999",
            patent_title="Parsed Patent",
            patent_date="2020-01-01",
            patent_abstract="Abstract content.",
            inventors=[{"name": "Bob Inventor"}],
            assignees=[{"name": "Tech Inc", "type": "organization"}],
            cpcs=[{"id": "H04L", "title": "Transmission"}]
        )
        
        parser = PatentsViewParser()
        doc = parser.parse(work)

        self.assertIsInstance(doc, CanonicalDocument)
        self.assertEqual(doc.doc_id, "patent:us:999")
        self.assertEqual(doc.title, "Parsed Patent")
        self.assertEqual(doc.abstract, "Abstract content.")
        self.assertEqual(doc.pub_date, "2020-01-01")
        self.assertEqual(doc.identifiers.patent_publication, "999")
        
        # Check authors (Inventors + Assignees)
        self.assertEqual(len(doc.authors), 2)
        self.assertTrue(any(a.name == "Bob Inventor" for a in doc.authors))
        self.assertTrue(any(a.name == "Tech Inc" for a in doc.authors))

        # Check concepts
        self.assertEqual(len(doc.concepts), 1)
        self.assertEqual(doc.concepts[0].id, "cpc:H04L")

    def test_parse_minimal_work(self):
        work = PatentsViewWork(
            patent_number="minimal",
            patent_title="Minimal",
            patent_date=None,
            patent_abstract=None
        )
        
        parser = PatentsViewParser()
        doc = parser.parse(work)

        self.assertEqual(doc.doc_id, "patent:us:minimal")
        self.assertEqual(doc.title, "Minimal")
        self.assertEqual(doc.abstract, "")
        self.assertEqual(doc.pub_date, "1970-01-01") # Fallback
