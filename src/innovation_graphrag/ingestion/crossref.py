from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CROSSREF_API_BASE_URL = "https://api.crossref.org"
DEFAULT_TIMEOUT_SECONDS = 30

logger = logging.getLogger(__name__)


class CrossrefError(RuntimeError):
    """Raised for Crossref API request and parsing failures."""


@dataclass(frozen=True)
class CrossrefAuthor:
    given: str | None
    family: str | None
    
    @property
    def name(self) -> str:
        parts = [p for p in (self.given, self.family) if p]
        return " ".join(parts) if parts else "Unknown Author"


@dataclass(frozen=True)
class CrossrefWork:
    """Minimal normalized representation of a Crossref work."""
    doi: str
    title: str
    container_title: str | None  # Journal/Conf name
    published_date: str | None # YYYY-MM-DD ideally, or parts
    type: str
    authors: list[CrossrefAuthor] = field(default_factory=list)
    subjects: list[str] = field(default_factory=list)
    abstract: str | None = None # Often missing in free tier, but we check

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


class CrossrefClient:
    """Typed Crossref client."""

    def __init__(
        self,
        base_url: str = CROSSREF_API_BASE_URL,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
        mailto: str | None = "innovation-graphrag@example.com", # Polite pool
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.mailto = mailto

    def search_works(
        self,
        query: str,
        rows: int = 20,
    ) -> list[CrossrefWork]:
        params = {
            "query": query,
            "rows": str(rows),
        }
        if self.mailto:
            params["mailto"] = self.mailto
        
        # Crossref uses /works endpoint
        payload = self._get_json("/works", params)
        message = payload.get("message", {})
        items = message.get("items", [])
        
        return [self._normalize_work(item) for item in items]

    def _get_json(self, path: str, params: Mapping[str, str]) -> dict[str, Any]:
        query = urlencode(params)
        url = f"{self.base_url}{path}?{query}"

        request = Request(url)
        request.add_header("Accept", "application/json")
        request.add_header("User-Agent", "innovation-graphrag-crossref-client/0.1")

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read()
        except Exception as exc:
            raise CrossrefError(f"Crossref request failed: {exc}") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise CrossrefError("Crossref response was not valid JSON") from exc

        if not isinstance(payload, dict):
            raise CrossrefError("Crossref response root is not a JSON object")

        return payload

    def _normalize_work(self, raw: dict[str, Any]) -> CrossrefWork:
        # Title
        title_list = raw.get("title", [])
        title = title_list[0] if title_list else "Untitled"

        # Container (Journal)
        container_list = raw.get("container-title", [])
        container = container_list[0] if container_list else None

        # Date
        # "published": {"date-parts": [[2023, 1, 15]]}
        published_date = None
        pub_obj = raw.get("published") or raw.get("created")
        if pub_obj:
            parts = pub_obj.get("date-parts", [])
            if parts and parts[0]:
                # YYYY or YYYY-MM or YYYY-MM-DD
                p = parts[0]
                if len(p) >= 3:
                    published_date = f"{p[0]:04d}-{p[1]:02d}-{p[2]:02d}"
                elif len(p) == 2:
                    published_date = f"{p[0]:04d}-{p[1]:02d}-01"
                elif len(p) == 1:
                    published_date = f"{p[0]:04d}-01-01"

        # Authors
        authors = []
        for a in raw.get("author", []):
            authors.append(CrossrefAuthor(
                given=a.get("given"),
                family=a.get("family")
            ))

        return CrossrefWork(
            doi=raw.get("DOI", ""),
            title=title,
            container_title=container,
            published_date=published_date,
            type=raw.get("type", "unknown"),
            authors=authors,
            subjects=raw.get("subject", []),
            abstract=raw.get("abstract") # Usually XML string if present
        )
