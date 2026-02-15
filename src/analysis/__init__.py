"""Analysis module for generating mock opportunities from retrieved context."""

from typing import Any


def generate_mock_opportunities(context: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return deterministic mock opportunities for demo/testing."""
    opportunities: list[dict[str, Any]] = []
    for idx, item in enumerate(context, start=1):
        opportunities.append(
            {
                "id": f"opp-{idx}",
                "title": f"Opportunity in {item['topic']}",
                "confidence": round(0.75 - (idx - 1) * 0.1, 2),
                "evidence": item,
            }
        )
    return opportunities
