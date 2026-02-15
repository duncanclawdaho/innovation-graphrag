"""Retrieval module for selecting entities relevant to a query."""

from typing import Any


def retrieve_context(query: str, entities: list[dict[str, Any]], top_k: int = 3) -> list[dict[str, Any]]:
    """Very small keyword-based retrieval."""
    q = query.lower().strip()
    ranked = [e for e in entities if q in e["topic"] or q in e["source"]]
    if not ranked:
        ranked = entities
    return ranked[:top_k]
