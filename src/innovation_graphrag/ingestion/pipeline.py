from dataclasses import dataclass


@dataclass
class SourceRecord:
    source: str
    external_id: str
    title: str


def ingest_stub() -> list[SourceRecord]:
    return [SourceRecord(source="openalex", external_id="W123", title="Mock paper")]
