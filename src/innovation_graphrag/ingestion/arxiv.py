from __future__ import annotations

import logging
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any

ARXIV_API_BASE_URL = "http://export.arxiv.org/api/query"
DEFAULT_TIMEOUT_SECONDS = 30

logger = logging.getLogger(__name__)

class ArxivError(RuntimeError):
    """Raised for arXiv API request and parsing failures."""

@dataclass(frozen=True)
class ArxivAuthor:
    name: str

@dataclass(frozen=True)
class ArxivWork:
    """Minimal normalized representation of an arXiv paper."""
    id: str  # e.g. http://arxiv.org/abs/2101.12345
    title: str
    summary: str
    published: str
    updated: str
    authors: list[ArxivAuthor] = field(default_factory=list)
    doi: str | None = None
    journal_ref: str | None = None
    categories: list[str] = field(default_factory=list)
    pdf_url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


class ArxivClient:
    """Simple arXiv API client."""

    def __init__(self, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS) -> None:
        self.timeout_seconds = timeout_seconds

    def search(
        self,
        query: str,
        start: int = 0,
        max_results: int = 10,
        sort_by: str = "relevance",
        sort_order: str = "descending"
    ) -> list[ArxivWork]:
        params = {
            "search_query": query,
            "start": start,
            "max_results": max_results,
            "sortBy": sort_by,
            "sortOrder": sort_order
        }
        
        encoded_params = urllib.parse.urlencode(params)
        url = f"{ARXIV_API_BASE_URL}?{encoded_params}"
        
        try:
            with urllib.request.urlopen(url, timeout=self.timeout_seconds) as response:
                xml_data = response.read()
        except Exception as exc:
            raise ArxivError(f"arXiv request failed: {exc}") from exc

        return self._parse_xml_response(xml_data)

    def _parse_xml_response(self, xml_data: bytes) -> list[ArxivWork]:
        try:
            root = ET.fromstring(xml_data)
        except ET.ParseError as exc:
            raise ArxivError("Invalid XML from arXiv") from exc

        # Namespace map
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        
        works = []
        for entry in root.findall("atom:entry", ns):
            work = self._parse_entry(entry, ns)
            works.append(work)
            
        return works

    def _parse_entry(self, entry: ET.Element, ns: dict[str, str]) -> ArxivWork:
        id_text = entry.find("atom:id", ns).text or ""
        title = entry.find("atom:title", ns).text or ""
        summary = entry.find("atom:summary", ns).text or ""
        published = entry.find("atom:published", ns).text or ""
        updated = entry.find("atom:updated", ns).text or ""
        
        authors = []
        for author in entry.findall("atom:author", ns):
            name = author.find("atom:name", ns).text or ""
            authors.append(ArxivAuthor(name=name))
            
        categories = []
        for cat in entry.findall("atom:category", ns):
            term = cat.get("term")
            if term:
                categories.append(term)
                
        # Links for DOI / PDF
        doi = None
        pdf_url = None
        for link in entry.findall("atom:link", ns):
            title_attr = link.get("title")
            rel_attr = link.get("rel")
            href = link.get("href")
            
            if title_attr == "doi" and href:
                doi = href.replace("http://dx.doi.org/", "").replace("https://doi.org/", "")
            if title_attr == "pdf" and href:
                pdf_url = href
            # Fallback for PDF if title not explicit but type is pdf
            if not pdf_url and link.get("type") == "application/pdf":
                pdf_url = href

        # Journal ref
        # Note: journal_ref is custom field in arxiv api (arxiv namespace), but elementtree needs namespace handling
        # It's usually under {http://arxiv.org/schemas/atom}journal_ref if present
        # Simplified check:
        journal_ref = None
        # naive iteration for arxiv namespace elements
        for child in entry:
            if "journal_ref" in child.tag:
                journal_ref = child.text
                break

        return ArxivWork(
            id=id_text,
            title=title.replace("\n", " ").strip(),
            summary=summary.replace("\n", " ").strip(),
            published=published,
            updated=updated,
            authors=authors,
            doi=doi,
            journal_ref=journal_ref,
            categories=categories,
            pdf_url=pdf_url
        )
