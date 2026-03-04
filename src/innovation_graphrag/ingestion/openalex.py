from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Iterator, Mapping, Sequence
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json


OPENALEX_API_BASE_URL = "https://api.openalex.org"
DEFAULT_TIMEOUT_SECONDS = 30


class OpenAlexError(RuntimeError):
    """Raised for OpenAlex API request and parsing failures."""


@dataclass(frozen=True)
class OpenAlexAuthor:
    id: str
    display_name: str
    orcid: str | None = None

@dataclass(frozen=True)
class OpenAlexInstitution:
    id: str
    display_name: str
    country_code: str | None = None
    type: str | None = None

@dataclass(frozen=True)
class OpenAlexAuthorship:
    author: OpenAlexAuthor
    institutions: list[OpenAlexInstitution]
    is_corresponding: bool = False

@dataclass(frozen=True)
class OpenAlexConcept:
    id: str
    display_name: str
    score: float
    level: int
    wikidata: str | None = None

@dataclass(frozen=True)
class OpenAlexWork:
    """Minimal normalized representation of an OpenAlex work."""

    id: str
    title: str
    doi: str | None
    publication_year: int | None
    cited_by_count: int
    work_type: str | None
    abstract_inverted_index: dict[str, list[int]] | None = None
    authorships: list[OpenAlexAuthorship] = field(default_factory=list)
    concepts: list[OpenAlexConcept] = field(default_factory=list)
    primary_location: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class OpenAlexWorksPage:
    """One OpenAlex works page result with normalized items and next cursor."""

    works: list[OpenAlexWork]
    next_cursor: str | None


class OpenAlexClient:
    """Small typed OpenAlex client focused on /works ingestion."""

    def __init__(
        self,
        base_url: str = OPENALEX_API_BASE_URL,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
        mailto: str | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.mailto = mailto

    def list_works(
        self,
        *,
        filter_expr: str,
        cursor: str = "*",
        per_page: int = 25,
        select_fields: Sequence[str] | None = None,
        sort: str | None = None,
    ) -> OpenAlexWorksPage:
        """
        Fetch one page of OpenAlex works.

        Args:
            filter_expr: OpenAlex filter expression, e.g. "concepts.id:C2778407487".
            cursor: Cursor for pagination. Use "*" for first page.
            per_page: Number of records per page (max OpenAlex limit is typically 200).
            select_fields: Optional list of fields to request from OpenAlex.
            sort: Optional sort field expression.
        """
        if per_page < 1:
            raise ValueError("per_page must be >= 1")

        params: dict[str, str] = {
            "filter": filter_expr,
            "cursor": cursor,
            "per-page": str(per_page),
        }
        if select_fields:
            params["select"] = ",".join(select_fields)
        if sort:
            params["sort"] = sort
        if self.mailto:
            params["mailto"] = self.mailto

        payload = self._get_json("/works", params)

        raw_results = payload.get("results", [])
        if not isinstance(raw_results, list):
            raise OpenAlexError("Unexpected OpenAlex payload: results is not a list")

        works = [normalize_work(item) for item in raw_results]

        meta = payload.get("meta", {})
        next_cursor = meta.get("next_cursor") if isinstance(meta, dict) else None
        if next_cursor is not None and not isinstance(next_cursor, str):
            next_cursor = None

        return OpenAlexWorksPage(works=works, next_cursor=next_cursor)

    def iter_works(
        self,
        *,
        filter_expr: str,
        per_page: int = 100,
        max_pages: int | None = None,
        max_results: int | None = None,
        select_fields: Sequence[str] | None = None,
        sort: str | None = None,
    ) -> Iterator[OpenAlexWork]:
        """Iterate through works across cursor pages."""
        yielded = 0
        page_count = 0
        cursor = "*"

        while True:
            if max_pages is not None and page_count >= max_pages:
                return

            page = self.list_works(
                filter_expr=filter_expr,
                cursor=cursor,
                per_page=per_page,
                select_fields=select_fields,
                sort=sort,
            )
            page_count += 1

            for work in page.works:
                if max_results is not None and yielded >= max_results:
                    return
                yielded += 1
                yield work

            if not page.next_cursor or page.next_cursor == cursor:
                return

            cursor = page.next_cursor

    def _get_json(self, path: str, params: Mapping[str, str]) -> dict[str, Any]:
        query = urlencode(params)
        url = f"{self.base_url}{path}?{query}"

        request = Request(url)
        request.add_header("Accept", "application/json")
        request.add_header("User-Agent", "innovation-graphrag-openalex-client/0.1")

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read()
        except Exception as exc:  # pragma: no cover - network exceptions vary by runtime
            raise OpenAlexError(f"OpenAlex request failed: {exc}") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise OpenAlexError("OpenAlex response was not valid JSON") from exc

        if not isinstance(payload, dict):
            raise OpenAlexError("OpenAlex response root is not a JSON object")

        return payload


def normalize_work(raw_work: Mapping[str, Any]) -> OpenAlexWork:
    """Normalize an OpenAlex works item into minimal typed fields."""
    work_id = _as_str(raw_work.get("id"))
    title = _as_str(raw_work.get("display_name"))

    if not work_id:
        raise OpenAlexError("OpenAlex work is missing required field: id")
    if not title:
        raise OpenAlexError("OpenAlex work is missing required field: display_name")

    doi = _as_str_or_none(raw_work.get("doi"))
    publication_year = _as_int_or_none(raw_work.get("publication_year"))
    cited_by_count = _as_int_or_zero(raw_work.get("cited_by_count"))
    work_type = _as_str_or_none(raw_work.get("type"))

    # Extract abstract if available (OpenAlex stores inverted index)
    abstract_index = raw_work.get("abstract_inverted_index")

    # Extract Authors & Institutions
    authorships = []
    for authorship in raw_work.get("authorships", []):
        author_data = authorship.get("author", {})
        inst_data_list = authorship.get("institutions", [])
        
        # Guard against malformed author data
        if not author_data.get("id") or not author_data.get("display_name"):
            continue

        author = OpenAlexAuthor(
            id=_as_str(author_data.get("id")),
            display_name=_as_str(author_data.get("display_name")),
            orcid=_as_str_or_none(author_data.get("orcid")),
        )
        
        institutions = []
        for inst in inst_data_list:
            institutions.append(
                OpenAlexInstitution(
                    id=_as_str(inst.get("id")),
                    display_name=_as_str(inst.get("display_name")),
                    country_code=_as_str_or_none(inst.get("country_code")),
                    type=_as_str_or_none(inst.get("type")),
                )
            )
        
        authorships.append(
            OpenAlexAuthorship(
                author=author,
                institutions=institutions,
                is_corresponding=authorship.get("is_corresponding", False)
            )
        )

    # Extract Concepts
    concepts = []
    for concept in raw_work.get("concepts", []):
        concepts.append(
            OpenAlexConcept(
                id=_as_str(concept.get("id")),
                display_name=_as_str(concept.get("display_name")),
                score=float(concept.get("score", 0.0)),
                level=int(concept.get("level", 0)),
                wikidata=_as_str_or_none(concept.get("wikidata")),
            )
        )

    return OpenAlexWork(
        id=work_id,
        title=title,
        doi=doi,
        publication_year=publication_year,
        cited_by_count=cited_by_count,
        work_type=work_type,
        abstract_inverted_index=abstract_index,
        authorships=authorships,
        concepts=concepts,
        primary_location=raw_work.get("primary_location"),
    )


def _as_str(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _as_str_or_none(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _as_int_or_none(value: Any) -> int | None:
    return value if isinstance(value, int) else None


def _as_int_or_zero(value: Any) -> int:
    return value if isinstance(value, int) else 0
