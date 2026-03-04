from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Iterator, Mapping, Sequence
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SEMANTIC_SCHOLAR_API_BASE_URL = "https://api.semanticscholar.org/graph/v1"
DEFAULT_TIMEOUT_SECONDS = 30


class SemanticScholarError(RuntimeError):
    """Raised for Semantic Scholar API request and parsing failures."""


@dataclass(frozen=True)
class SemanticScholarAuthor:
    authorId: str
    name: str

@dataclass(frozen=True)
class SemanticScholarWork:
    """Minimal normalized representation of a Semantic Scholar paper."""
    paperId: str
    title: str
    abstract: str | None
    year: int | None
    citationCount: int
    fieldsOfStudy: list[str] | None
    authors: list[SemanticScholarAuthor] = field(default_factory=list)
    url: str | None = None
    doi: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


class SemanticScholarClient:
    """Typed Semantic Scholar client focused on paper search."""

    def __init__(
        self,
        base_url: str = SEMANTIC_SCHOLAR_API_BASE_URL,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
        api_key: str | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.api_key = api_key

    def search_papers(
        self,
        query: str,
        limit: int = 10,
        offset: int = 0,
        fields: str = "paperId,title,abstract,year,citationCount,fieldsOfStudy,authors,url,externalIds",
    ) -> list[SemanticScholarWork]:
        """
        Search for papers on Semantic Scholar.
        """
        params = {
            "query": query,
            "limit": str(limit),
            "offset": str(offset),
            "fields": fields,
        }
        
        payload = self._get_json("/paper/search", params)
        data = payload.get("data", [])
        
        return [self._normalize_work(item) for item in data]

    def _get_json(self, path: str, params: Mapping[str, str]) -> dict[str, Any]:
        query = urlencode(params)
        url = f"{self.base_url}{path}?{query}"

        request = Request(url)
        request.add_header("Accept", "application/json")
        request.add_header("User-Agent", "innovation-graphrag-semanticscholar-client/0.1")
        if self.api_key:
            request.add_header("x-api-key", self.api_key)

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read()
        except Exception as exc:
            raise SemanticScholarError(f"Semantic Scholar request failed: {exc}") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SemanticScholarError("Semantic Scholar response was not valid JSON") from exc

        if not isinstance(payload, dict):
            raise SemanticScholarError("Semantic Scholar response root is not a JSON object")

        return payload

    def _normalize_work(self, raw: dict[str, Any]) -> SemanticScholarWork:
        authors = []
        for author in raw.get("authors", []):
            authors.append(SemanticScholarAuthor(
                authorId=str(author.get("authorId", "")),
                name=str(author.get("name", ""))
            ))
            
        external_ids = raw.get("externalIds", {})
        doi = external_ids.get("DOI")

        return SemanticScholarWork(
            paperId=str(raw.get("paperId", "")),
            title=str(raw.get("title", "")),
            abstract=raw.get("abstract"),
            year=raw.get("year"),
            citationCount=int(raw.get("citationCount", 0) or 0),
            fieldsOfStudy=raw.get("fieldsOfStudy"),
            authors=authors,
            url=raw.get("url"),
            doi=doi
        )
