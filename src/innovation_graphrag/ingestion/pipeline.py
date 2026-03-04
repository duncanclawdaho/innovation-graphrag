from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from innovation_graphrag.extraction.provenance import ProvenanceEvent, build_parse_run_provenance
from innovation_graphrag.ingestion.models import CanonicalDocument
from innovation_graphrag.ingestion.parsers import DocumentParser
from innovation_graphrag.storage.adapters import DocumentUpsertAdapter, InMemoryDocumentStore


@dataclass(frozen=True)
class ParseRunResult:
    documents: list[CanonicalDocument]
    provenance_event: ProvenanceEvent


from innovation_graphrag.retrieval.embedding import EmbeddingService

def run_parse_pipeline(
    *,
    raw_records: Iterable[Any],
    parser: DocumentParser,
    upsert_adapter: DocumentUpsertAdapter,
    embedding_service: EmbeddingService | None = None,
) -> ParseRunResult:
    parsed_documents: list[CanonicalDocument] = []

    for raw_record in raw_records:
        canonical = parser.parse(raw_record)
        
        # Generate Embedding if service provided
        embedding = None
        if embedding_service and canonical.abstract:
            # Combined text for embedding
            text = f"{canonical.title}. {canonical.abstract}"
            embedding = embedding_service.embed_text(text)
            
        if hasattr(upsert_adapter, 'upsert'):
            # Check if adapter supports embedding arg
            import inspect
            sig = inspect.signature(upsert_adapter.upsert)
            if 'embedding' in sig.parameters:
                upsert_adapter.upsert(canonical, embedding=embedding)
            else:
                upsert_adapter.upsert(canonical)
        
        parsed_documents.append(canonical)

    provenance_event = build_parse_run_provenance(
        source_name=parser.source_name,
        source_uri=parser.source_uri,
        license_name=parser.license_name,
    )
    return ParseRunResult(documents=parsed_documents, provenance_event=provenance_event)


def ingest_stub() -> list[CanonicalDocument]:
    from innovation_graphrag.ingestion.openalex import OpenAlexWork
    from innovation_graphrag.ingestion.parsers import OpenAlexWorkParser

    parser = OpenAlexWorkParser()
    store = InMemoryDocumentStore()
    result = run_parse_pipeline(
        raw_records=[
            OpenAlexWork(
                id="https://openalex.org/W123",
                title="Mock paper",
                doi=None,
                publication_year=2024,
                cited_by_count=0,
                work_type="article",
            )
        ],
        parser=parser,
        upsert_adapter=store,
    )
    return result.documents
