"""Ingestion module for loading source documents."""

from typing import Any


def load_documents(limit: int = 3) -> list[dict[str, Any]]:
    """Return a small in-memory sample corpus."""
    docs = [
        {"id": "doc-1", "title": "Battery electrolyte stability", "source": "paper"},
        {"id": "doc-2", "title": "Solid-state separator patent", "source": "patent"},
        {"id": "doc-3", "title": "Fast charging thermal constraints", "source": "paper"},
    ]
    return docs[:limit]
