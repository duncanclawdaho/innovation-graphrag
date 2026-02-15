"""Extraction module for deriving simple entities from text metadata."""

from typing import Any


def extract_entities(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Create lightweight entities from documents."""
    entities: list[dict[str, Any]] = []
    for doc in documents:
        entities.append(
            {
                "document_id": doc["id"],
                "topic": doc["title"].split()[0].lower(),
                "source": doc["source"],
            }
        )
    return entities
