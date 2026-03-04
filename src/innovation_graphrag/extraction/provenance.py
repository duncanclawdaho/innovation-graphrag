from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class SourceSpan:
    section: str
    char_start: int
    char_end: int


@dataclass(frozen=True)
class ProvenanceEvent:
    source_name: str
    source_uri: str
    license: str
    retrieved_at: str
    extraction_model: str
    extraction_version: str
    source_span: SourceSpan
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["source_span"] = asdict(self.source_span)
        return payload


def build_parse_run_provenance(
    *,
    source_name: str,
    source_uri: str,
    license_name: str,
    extraction_model: str = "deterministic-parser",
    extraction_version: str = "v0.1",
    confidence: float = 1.0,
) -> ProvenanceEvent:
    return ProvenanceEvent(
        source_name=source_name,
        source_uri=source_uri,
        license=license_name,
        retrieved_at=datetime.now(UTC).isoformat(),
        extraction_model=extraction_model,
        extraction_version=extraction_version,
        source_span=SourceSpan(section="document", char_start=0, char_end=0),
        confidence=confidence,
    )
