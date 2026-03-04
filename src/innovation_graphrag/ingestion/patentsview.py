from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PATENTSVIEW_API_BASE_URL = "https://search.patentsview.org/api/v1"
DEFAULT_TIMEOUT_SECONDS = 30


class PatentsViewError(RuntimeError):
    """Raised for PatentsView API request and parsing failures."""


@dataclass(frozen=True)
class PatentsViewWork:
    """Minimal normalized representation of a PatentsView patent."""
    patent_number: str
    patent_title: str
    patent_date: str | None
    patent_abstract: str | None
    inventors: list[dict[str, str]] = field(default_factory=list)
    assignees: list[dict[str, str]] = field(default_factory=list)
    cpcs: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


class PatentsViewClient:
    """Typed PatentsView client focused on patent search."""

    def __init__(
        self,
        base_url: str = PATENTSVIEW_API_BASE_URL,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def search_patents(
        self,
        query: str,
        per_page: int = 25,
    ) -> list[PatentsViewWork]:
        """
        Search for patents on PatentsView.
        query is expected to be a raw text search string, which we will wrap in _text_any for patent_title/patent_abstract
        """
        # Constructing a simple query object: {"_text_any": {"patent_title": query, "patent_abstract": query}}
        q_obj = {"_text_any": {"patent_title": query, "patent_abstract": query}}
        
        # Fields to retrieve
        f_list = [
            "patent_number", "patent_title", "patent_date", "patent_abstract",
            "inventors.inventor_first_name", "inventors.inventor_last_name",
            "assignees.assignee_organization", "assignees.assignee_first_name", "assignees.assignee_last_name",
            "cpcs.cpc_group_id", "cpcs.cpc_group_title"
        ]
        
        # Options
        o_obj = {"size": per_page}

        params = {
            "q": json.dumps(q_obj),
            "f": json.dumps(f_list),
            "o": json.dumps(o_obj)
        }
        
        payload = self._get_json("/patent/", params)
        patents_data = payload.get("patents", [])
        
        return [self._normalize_work(item) for item in patents_data]

    def _get_json(self, path: str, params: Mapping[str, str]) -> dict[str, Any]:
        query = urlencode(params)
        url = f"{self.base_url}{path}?{query}"

        request = Request(url)
        request.add_header("Accept", "application/json")
        request.add_header("User-Agent", "innovation-graphrag-patentsview-client/0.1")

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read()
        except Exception as exc:
            raise PatentsViewError(f"PatentsView request failed: {exc}") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise PatentsViewError("PatentsView response was not valid JSON") from exc

        if not isinstance(payload, dict):
            raise PatentsViewError("PatentsView response root is not a JSON object")

        return payload

    def _normalize_work(self, raw: dict[str, Any]) -> PatentsViewWork:
        # Inventors
        # Note: API 2.0 returns nested lists/objects slightly differently, but let's assume raw is flattened per patent
        # The API usually returns "inventors": [{"inventor_first_name": "..."}]
        inventors = []
        for inv in raw.get("inventors", []):
            fname = inv.get("inventor_first_name")
            lname = inv.get("inventor_last_name")
            if fname or lname:
                name = f"{fname or ''} {lname or ''}".strip()
                inventors.append({"name": name})

        # Assignees
        assignees = []
        for ass in raw.get("assignees", []):
            org = ass.get("assignee_organization")
            fname = ass.get("assignee_first_name")
            lname = ass.get("assignee_last_name")
            if org:
                assignees.append({"name": org, "type": "organization"})
            elif fname or lname:
                name = f"{fname or ''} {lname or ''}".strip()
                assignees.append({"name": name, "type": "person"})

        # CPCs
        cpcs = []
        for cpc in raw.get("cpcs", []):
            gid = cpc.get("cpc_group_id")
            title = cpc.get("cpc_group_title")
            if gid:
                cpcs.append({"id": gid, "title": title or ""})

        return PatentsViewWork(
            patent_number=str(raw.get("patent_number", "")),
            patent_title=str(raw.get("patent_title", "")),
            patent_date=raw.get("patent_date"),
            patent_abstract=raw.get("patent_abstract"),
            inventors=inventors,
            assignees=assignees,
            cpcs=cpcs
        )
