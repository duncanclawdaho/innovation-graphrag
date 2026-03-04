from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from innovation_graphrag.ingestion.models import Author, CanonicalDocument, Claim, Concept, Identifiers, Section
from innovation_graphrag.ingestion.openalex import OpenAlexWork, OpenAlexAuthor, OpenAlexInstitution, OpenAlexAuthorship, OpenAlexConcept
from innovation_graphrag.ingestion.semanticscholar import SemanticScholarWork, SemanticScholarAuthor
from innovation_graphrag.ingestion.arxiv import ArxivWork, ArxivAuthor
from innovation_graphrag.ingestion.patentsview import PatentsViewWork
from innovation_graphrag.ingestion.crossref import CrossrefWork, CrossrefAuthor


class DocumentParser(Protocol):
    source_name: str
    source_uri: str
    license_name: str

    def parse(self, raw_record: Any) -> CanonicalDocument: ...


@dataclass(frozen=True)
class OpenAlexWorkParser:
    source_name: str = "openalex"
    source_uri: str = "https://api.openalex.org/works"
    license_name: str = "CC0"

    def parse(self, raw_record: OpenAlexWork | Mapping[str, Any]) -> CanonicalDocument:
        if isinstance(raw_record, dict):
            # Fallback for raw dicts (limited support)
            work = _coerce_openalex_work(raw_record)
        else:
            work = raw_record

        # Reconstruct Abstract
        abstract = ""
        if work.abstract_inverted_index:
            tokens = {}
            for word, positions in work.abstract_inverted_index.items():
                for pos in positions:
                    tokens[pos] = word
            if tokens:
                sorted_positions = sorted(tokens.keys())
                abstract = " ".join(tokens[pos] for pos in sorted_positions)

        sections = [Section(section_type="title", text=work.title)]
        if abstract:
            sections.append(Section(section_type="abstract", text=abstract))

        # Map Authors
        authors = []
        for authorship in work.authorships:
            affiliations = [inst.display_name for inst in authorship.institutions]
            authors.append(
                Author(
                    name=authorship.author.display_name,
                    id=authorship.author.id,
                    affiliations=affiliations
                )
            )

        # Map Concepts
        concepts = []
        for concept in work.concepts:
            concepts.append(
                Concept(
                    id=concept.id,
                    display_name=concept.display_name,
                    score=concept.score
                )
            )

        return CanonicalDocument(
            doc_id=f"paper:openalex:{_openalex_local_id(work.id)}",
            doc_type="paper",
            title=work.title,
            abstract=abstract,
            pub_date=_year_to_date(work.publication_year),
            language="en",
            source=self.source_name,
            identifiers=Identifiers(doi=_normalize_doi(work.doi)),
            sections=sections,
            authors=authors,
            concepts=concepts,
        )


@dataclass(frozen=True)
class SemanticScholarParser:
    source_name: str = "semanticscholar"
    source_uri: str = "https://api.semanticscholar.org/graph/v1"
    license_name: str = "S2-License"

    def parse(self, raw_record: SemanticScholarWork | Mapping[str, Any]) -> CanonicalDocument:
        # Assuming raw_record is SemanticScholarWork
        if isinstance(raw_record, dict):
            work = _coerce_semanticscholar_work(raw_record)
        else:
            work = raw_record
        
        abstract = work.abstract or ""
        sections = [Section(section_type="title", text=work.title)]
        if abstract:
            sections.append(Section(section_type="abstract", text=abstract))

        authors = []
        for author in work.authors:
            authors.append(Author(name=author.name, id=f"s2:{author.authorId}"))
            
        return CanonicalDocument(
            doc_id=f"paper:s2:{work.paperId}",
            doc_type="paper",
            title=work.title,
            abstract=abstract,
            pub_date=_year_to_date(work.year),
            language="en",
            source=self.source_name,
            identifiers=Identifiers(doi=_normalize_doi(work.doi)),
            sections=sections,
            authors=authors,
            concepts=[],
        )


@dataclass(frozen=True)
class ArxivParser:
    source_name: str = "arxiv"
    source_uri: str = "http://export.arxiv.org/api/query"
    license_name: str = "cc-by-nc-sa"

    def parse(self, raw_record: ArxivWork | Mapping[str, Any]) -> CanonicalDocument:
        if isinstance(raw_record, dict):
            # This is technically not correct if we pass a dict to ArxivParser,
            # but for consistency with others we might need a _coerce...
            # For now assume it is an ArxivWork object.
            # Or just wrap it in minimal coercion?
            work = ArxivWork(
                id=raw_record.get("id"),
                title=raw_record.get("title"),
                summary=raw_record.get("summary"),
                published=raw_record.get("published"),
                updated=raw_record.get("updated")
            )
        else:
            work = raw_record
        
        abstract = work.summary or ""
        sections = [Section(section_type="title", text=work.title)]
        if abstract:
            sections.append(Section(section_type="abstract", text=abstract))

        authors = []
        for author in work.authors:
            # arXiv author names are strings, ID is usually missing or just name
            authors.append(Author(name=author.name, id=f"arxiv:author:{author.name}"))
            
        concepts = []
        for cat in work.categories:
            concepts.append(Concept(id=f"arxiv:cat:{cat}", display_name=cat, score=1.0))

        # ID typically http://arxiv.org/abs/2101.12345v1 -> arxiv:2101.12345v1
        local_id = work.id.split("/abs/")[-1] if "/abs/" in work.id else work.id
        
        return CanonicalDocument(
            doc_id=f"paper:arxiv:{local_id}",
            doc_type="paper",
            title=work.title,
            abstract=abstract,
            pub_date=_normalize_date(work.published), # Tries YYYY-MM-DD
            language="en",
            source=self.source_name,
            identifiers=Identifiers(doi=work.doi, arxiv=local_id),
            sections=sections,
            authors=authors,
            concepts=concepts,
        )


@dataclass(frozen=True)
class ArxivParser:
    source_name: str = "arxiv"
    source_uri: str = "http://export.arxiv.org/api/query"
    license_name: str = "cc-by-nc-sa"

    def parse(self, raw_record: ArxivWork | Mapping[str, Any]) -> CanonicalDocument:
        if isinstance(raw_record, dict):
            work = ArxivWork(
                id=raw_record.get("id"),
                title=raw_record.get("title"),
                summary=raw_record.get("summary"),
                published=raw_record.get("published"),
                updated=raw_record.get("updated")
            )
        else:
            work = raw_record
        
        abstract = work.summary or ""
        sections = [Section(section_type="title", text=work.title)]
        if abstract:
            sections.append(Section(section_type="abstract", text=abstract))

        authors = []
        for author in work.authors:
            authors.append(Author(name=author.name, id=f"arxiv:author:{author.name}"))
            
        concepts = []
        for cat in work.categories:
            concepts.append(Concept(id=f"arxiv:cat:{cat}", display_name=cat, score=1.0))

        local_id = work.id.split("/abs/")[-1] if "/abs/" in work.id else work.id
        
        return CanonicalDocument(
            doc_id=f"paper:arxiv:{local_id}",
            doc_type="paper",
            title=work.title,
            abstract=abstract,
            pub_date=_normalize_date(work.published),
            language="en",
            source=self.source_name,
            identifiers=Identifiers(doi=work.doi, arxiv=local_id),
            sections=sections,
            authors=authors,
            concepts=concepts,
        )


@dataclass(frozen=True)
class PatentsViewParser:
    source_name: str = "patentsview"
    source_uri: str = "https://api.patentsview.org"
    license_name: str = "us-public-domain"

    def parse(self, raw_record: PatentsViewWork | Mapping[str, Any]) -> CanonicalDocument:
        if isinstance(raw_record, dict):
            # Minimal coercion if needed, but assuming typed object for now
            # You would implement _coerce_patentsview_work if dealing with raw dicts
            pass
        work = raw_record # Type hint assumes PatentsViewWork for now

        abstract = work.patent_abstract or ""
        sections = [Section(section_type="title", text=work.patent_title)]
        if abstract:
            sections.append(Section(section_type="abstract", text=abstract))

        authors = []
        # Map Inventors to Authors
        for inv in work.inventors:
            authors.append(Author(name=inv["name"], id=f"patentsview:inventor:{inv['name']}"))
        # Map Assignees to Affiliations? Or treat as Authors too?
        # Typically assignees are institutions. We can add them as authors or just Concepts/Affiliations.
        # For simplicity, let's treat Assignees as Authors (Organizations) for now or skip them.
        # GraphRAG model doesn't strictly separate Org vs Person in Author list yet.
        for ass in work.assignees:
             authors.append(Author(name=ass["name"], id=f"patentsview:assignee:{ass['name']}"))

        concepts = []
        for cpc in work.cpcs:
            concepts.append(Concept(id=f"cpc:{cpc['id']}", display_name=cpc['title'] or cpc['id'], score=1.0))

        return CanonicalDocument(
            doc_id=f"patent:us:{work.patent_number}",
            doc_type="patent",
            title=work.patent_title,
            abstract=abstract,
            pub_date=work.patent_date or "1970-01-01",
            language="en",
            source=self.source_name,
            identifiers=Identifiers(patent_publication=work.patent_number),
            sections=sections,
            authors=authors,
            concepts=concepts,
        )


@dataclass(frozen=True)
class CrossrefParser:
    source_name: str = "crossref"
    source_uri: str = "https://api.crossref.org"
    license_name: str = "metadata-license"

    def parse(self, raw_record: CrossrefWork | Mapping[str, Any]) -> CanonicalDocument:
        if isinstance(raw_record, dict):
            # Minimal coercion if needed
            pass
        work = raw_record # Type hint assumes CrossrefWork for now

        abstract = work.abstract or ""
        sections = [Section(section_type="title", text=work.title)]
        if abstract:
            sections.append(Section(section_type="abstract", text=abstract))

        authors = []
        for author in work.authors:
            authors.append(Author(name=author.name, id=f"crossref:author:{_clean_id(author.name)}"))
            
        concepts = []
        for subj in work.subjects:
            concepts.append(Concept(id=f"crossref:subject:{_clean_id(subj)}", display_name=subj, score=1.0))

        # Use DOI as main ID part if available
        local_id = work.doi.lower() if work.doi else f"untitled-{work.published_date}"
        
        return CanonicalDocument(
            doc_id=f"paper:crossref:{local_id}",
            doc_type="paper",
            title=work.title,
            abstract=abstract,
            pub_date=work.published_date or "1970-01-01",
            language="en",
            source=self.source_name,
            identifiers=Identifiers(doi=work.doi),
            sections=sections,
            authors=authors,
            concepts=concepts,
        )

def _clean_id(text: str) -> str:
    return text.lower().replace(" ", "-").replace("/", "-")


@dataclass(frozen=True)
class PriorArtPatentParser:
    source_name: str = "prior-art"
    source_uri: str = "https://example.invalid/prior-art"
    license_name: str = "unknown"

    def parse(self, raw_record: Mapping[str, Any]) -> CanonicalDocument:
        publication = _as_non_empty(raw_record.get("publication_number"))
        title = _as_non_empty(raw_record.get("title"))
        claim_text = _as_non_empty(raw_record.get("claim_text"))

        if not publication or not title or not claim_text:
            raise ValueError("Prior-art record requires publication_number, title, and claim_text")

        return CanonicalDocument(
            doc_id=f"patent:{publication.lower()}",
            doc_type="patent",
            title=title,
            abstract=_as_non_empty(raw_record.get("abstract")),
            pub_date=_normalize_date(_as_non_empty(raw_record.get("pub_date")) or "1970-01-01"),
            language=_as_non_empty(raw_record.get("language")) or "en",
            source=self.source_name,
            identifiers=Identifiers(patent_publication=publication),
            sections=[Section(section_type="title", text=title)],
            claims=[Claim(claim_no=1, text=claim_text, independent=True)],
        )


def _coerce_semanticscholar_work(raw_record: Mapping[str, Any]) -> SemanticScholarWork:
    if isinstance(raw_record, SemanticScholarWork):
        return raw_record
    
    authors = [
        SemanticScholarAuthor(authorId=str(a.get("authorId", "")), name=str(a.get("name", "")))
        for a in raw_record.get("authors", [])
    ]
    
    return SemanticScholarWork(
        paperId=str(raw_record.get("paperId", "")),
        title=str(raw_record.get("title", "")),
        abstract=raw_record.get("abstract"),
        year=raw_record.get("year"),
        citationCount=int(raw_record.get("citationCount", 0)),
        fieldsOfStudy=raw_record.get("fieldsOfStudy"),
        authors=authors,
        url=raw_record.get("url"),
        doi=raw_record.get("doi")
    )


def _coerce_openalex_work(raw_record: OpenAlexWork | Mapping[str, Any]) -> OpenAlexWork:
    if isinstance(raw_record, OpenAlexWork):
        return raw_record

    return OpenAlexWork(
        id=_as_non_empty(raw_record.get("id")) or "",
        title=_as_non_empty(raw_record.get("title")) or _as_non_empty(raw_record.get("display_name")) or "",
        doi=_as_non_empty(raw_record.get("doi")),
        publication_year=_as_int_or_none(raw_record.get("publication_year")),
        cited_by_count=_as_int_or_none(raw_record.get("cited_by_count")) or 0,
        work_type=_as_non_empty(raw_record.get("type")),
        abstract_inverted_index=raw_record.get("abstract_inverted_index"),
        authorships=[],
        concepts=[],
        primary_location=None
    )


def _openalex_local_id(work_id: str) -> str:
    return work_id.rstrip("/").split("/")[-1].lower()


def _year_to_date(year: int | None) -> str:
    if year is None:
        return "1970-01-01"
    return f"{year:04d}-01-01"


def _normalize_date(value: str) -> str:
    parts = value.split("-")
    if len(parts) == 3 and all(part.isdigit() for part in parts):
        yyyy, mm, dd = parts
        return f"{int(yyyy):04d}-{int(mm):02d}-{int(dd):02d}"
    return "1970-01-01"


def _normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    normalized = doi.strip().lower()
    if normalized.startswith("https://doi.org/"):
        normalized = normalized.removeprefix("https://doi.org/")
    if normalized.startswith("http://doi.org/"):
        normalized = normalized.removeprefix("http://doi.org/")
    return normalized or None


def _as_non_empty(value: Any) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return None


def _as_int_or_none(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    return None
