from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal


DocType = Literal["paper", "patent"]


@dataclass(frozen=True)
class Identifiers:
    doi: str | None = None
    pmid: str | None = None
    arxiv: str | None = None
    patent_publication: str | None = None
    patent_application: str | None = None
    patent_family: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass(frozen=True)
class Section:
    section_type: str
    text: str
    page_start: int | None = None
    page_end: int | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"section_type": self.section_type, "text": self.text}
        if self.page_start is not None:
            payload["page_start"] = self.page_start
        if self.page_end is not None:
            payload["page_end"] = self.page_end
        return payload


@dataclass(frozen=True)
class Claim:
    claim_no: int
    text: str
    independent: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Author:
    name: str
    id: str | None = None
    affiliations: list[str] = field(default_factory=list)

@dataclass(frozen=True)
class Concept:
    id: str
    display_name: str
    score: float

@dataclass(frozen=True)
class Author:
    name: str
    id: str | None = None
    affiliations: list[str] = field(default_factory=list)

@dataclass(frozen=True)
class Concept:
    id: str
    display_name: str
    score: float

@dataclass(frozen=True)
class CanonicalDocument:
    doc_id: str
    doc_type: DocType
    title: str
    abstract: str
    pub_date: str
    language: str
    source: str
    identifiers: Identifiers = field(default_factory=Identifiers)
    sections: list[Section] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)
    # GraphRAG enhancements
    authors: list[Author] = field(default_factory=list)
    concepts: list[Concept] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "doc_id": self.doc_id,
            "doc_type": self.doc_type,
            "title": self.title,
            "abstract": self.abstract,
            "pub_date": self.pub_date,
            "language": self.language,
            "source": self.source,
            "identifiers": self.identifiers.to_dict(),
            "sections": [section.to_dict() for section in self.sections],
            "authors": [asdict(a) for a in self.authors],
            "concepts": [asdict(c) for c in self.concepts],
        }
        if self.doc_type == "patent":
            payload["claims"] = [claim.to_dict() for claim in self.claims]
        return payload
