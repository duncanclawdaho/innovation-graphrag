from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class WhitespaceMetrics:
    science_momentum: float
    patent_crowding: float
    translation_gap: float
    feasibility: float
    risk: float
    whitespace_score: float
    priority: str

class WhitespaceAnalyzer:
    def __init__(self, adapter):
        self.adapter = adapter

    def analyze(self, topic_query: str) -> WhitespaceMetrics:
        """
        Analyze whitespace for a topic by querying the graph.
        """
        stats = self._get_graph_stats(topic_query)
        
        # 1. Science Momentum: Normalized citation count or publication velocity
        # Heuristic: Average citations per paper in this topic (if available), or just volume of recent papers
        # For SQLite/Neo4j, we might not have citation counts for all docs yet (OpenAlex/S2 provide them).
        # Let's use document count as a proxy for momentum if citations missing.
        doc_count = stats.get("doc_count", 0)
        recent_doc_count = stats.get("recent_doc_count", 0)
        
        science_momentum = min(1.0, doc_count / 50.0) # Saturation at 50 papers for this demo
        if doc_count > 0:
            science_momentum = 0.5 + (0.5 * (recent_doc_count / doc_count))

        # 2. Patent Crowding: Ratio of Patent docs to Total docs
        # We need a way to distinguish patents. Our doc_type='patent' handles this.
        patent_count = stats.get("patent_count", 0)
        patent_crowding = 0.0
        if doc_count > 0:
            patent_crowding = patent_count / doc_count

        # 3. Translation Gap: Inverse of (Concept Overlap between Papers and Patents)
        # If papers talk about X and Patents talk about X, gap is low.
        # If papers talk about X and Patents don't, gap is high (Opportunity).
        # Simplified: If science_momentum is high and patent_crowding is low -> High Gap.
        translation_gap = max(0.0, science_momentum - patent_crowding)

        # 4. Feasibility: Concept density (Are there many connected concepts? -> Mature field)
        # High connectivity = Higher feasibility
        concept_count = stats.get("concept_count", 0)
        feasibility = min(1.0, concept_count / 20.0)

        # 5. Risk: Inverse of feasibility (Simple proxy)
        risk = 1.0 - feasibility

        # Score Calculation (Original Formula)
        # score = science_momentum - patent_crowding + translation_gap + feasibility - risk
        # Let's refine it to be 0-1
        # Opportunity = (Gap * Feasibility) / (Risk + Crowding + epsilon)
        raw_score = (science_momentum * 0.3) + (translation_gap * 0.4) + (feasibility * 0.3) - (patent_crowding * 0.5)
        whitespace_score = max(0.0, min(1.0, raw_score))

        priority = "low"
        if whitespace_score > 0.7:
            priority = "high"
        elif whitespace_score > 0.4:
            priority = "medium"

        return WhitespaceMetrics(
            science_momentum=round(science_momentum, 2),
            patent_crowding=round(patent_crowding, 2),
            translation_gap=round(translation_gap, 2),
            feasibility=round(feasibility, 2),
            risk=round(risk, 2),
            whitespace_score=round(whitespace_score, 2),
            priority=priority
        )

    def _get_graph_stats(self, query: str) -> dict[str, int]:
        # This implementation depends on the adapter type (SQLite vs Neo4j)
        # For now, assuming SQLite for the active session
        stats = {
            "doc_count": 0,
            "recent_doc_count": 0,
            "patent_count": 0,
            "concept_count": 0
        }
        
        # SQLite implementation
        if hasattr(self.adapter, "_conn"):
            with self.adapter._conn:
                # Total docs matching somewhat (Naive: all docs in current context/db for the topic)
                # Ideally we filter by the query string if we indexed it, or we assume the DB IS the topic context.
                # For this MVP, we assume the DB is populated with the topic of interest.
                
                # Docs
                row = self.adapter._conn.execute("SELECT count(*) FROM documents").fetchone()
                stats["doc_count"] = row[0]
                
                # Patents
                row = self.adapter._conn.execute("SELECT count(*) FROM documents WHERE type='patent'").fetchone()
                stats["patent_count"] = row[0]
                
                # Recent (e.g. > 2023)
                # SQLite pub_date is TEXT YYYY-MM-DD
                row = self.adapter._conn.execute("SELECT count(*) FROM documents WHERE pub_date >= '2023-01-01'").fetchone()
                stats["recent_doc_count"] = row[0]
                
                # Concepts
                row = self.adapter._conn.execute("SELECT count(*) FROM concepts").fetchone()
                stats["concept_count"] = row[0]
        
        # Neo4j implementation stub
        # if hasattr(self.adapter, "_driver"): ...
        
        return stats

def score_whitespace(science_momentum: float, patent_crowding: float, translation_gap: float, feasibility: float, risk: float) -> float:
    # Legacy function for backward compatibility
    return max(0.0, min(1.0, science_momentum - patent_crowding + translation_gap + feasibility - risk))
