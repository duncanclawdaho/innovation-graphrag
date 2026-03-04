from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from innovation_graphrag.ingestion.models import CanonicalDocument


class DocumentUpsertAdapter(Protocol):
    def upsert(self, document: CanonicalDocument) -> None: ...


@dataclass
class InMemoryDocumentStore(DocumentUpsertAdapter):
    documents: dict[str, CanonicalDocument] = field(default_factory=dict)

    def upsert(self, document: CanonicalDocument) -> None:
        self.documents[document.doc_id] = document

    def count(self) -> int:
        return len(self.documents)
