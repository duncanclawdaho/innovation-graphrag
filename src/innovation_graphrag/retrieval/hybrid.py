from __future__ import annotations

import logging
import json
import numpy as np
from dataclasses import dataclass
from typing import Any

from innovation_graphrag.retrieval.embedding import EmbeddingService
from innovation_graphrag.storage.sqlite import SQLiteAdapter

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    doc_id: str
    title: str
    abstract: str
    score: float
    concepts: list[str]
    authors: list[str]

class HybridRetriever:
    def __init__(self, adapter: SQLiteAdapter, embedding_service: EmbeddingService):
        self.adapter = adapter
        self.embedder = embedding_service

    def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        query_vec = self.embedder.embed_text(query)
        if not query_vec:
            return []

        # Fetch all doc embeddings
        # NOTE: For production, use Vector DB (Chroma/pgvector). 
        # For this demo (<10k docs), in-memory numpy scan is fast enough.
        docs = []
        with self.adapter._conn:
            rows = self.adapter._conn.execute(
                "SELECT id, title, abstract, embedding FROM documents WHERE embedding IS NOT NULL"
            ).fetchall()
            for r in rows:
                if r[3]:
                    docs.append({
                        "id": r[0],
                        "title": r[1],
                        "abstract": r[2],
                        "vec": np.array(json.loads(r[3]))
                    })

        if not docs:
            return []

        # Cosine Similarity
        q = np.array(query_vec)
        q_norm = np.linalg.norm(q)
        
        results = []
        for d in docs:
            d_vec = d["vec"]
            d_norm = np.linalg.norm(d_vec)
            if d_norm == 0 or q_norm == 0:
                sim = 0.0
            else:
                sim = np.dot(q, d_vec) / (q_norm * d_norm)
            
            if sim > 0.1: # Minimal threshold
                results.append((sim, d))

        results.sort(key=lambda x: x[0], reverse=True)
        top_k = results[:limit]

        # Hydrate with Graph Data (Authors/Concepts)
        final_results = []
        for score, doc in top_k:
            doc_id = doc["id"]
            
            # Fetch Authors
            auth_rows = self.adapter._conn.execute(
                "SELECT a.name FROM authors a JOIN authorships auth ON a.id = auth.author_id WHERE auth.doc_id = ?", 
                (doc_id,)
            ).fetchall()
            authors = [r[0] for r in auth_rows]

            # Fetch Concepts
            conc_rows = self.adapter._conn.execute(
                "SELECT c.name FROM concepts c JOIN doc_concepts dc ON c.id = dc.concept_id WHERE dc.doc_id = ?",
                (doc_id,)
            ).fetchall()
            concepts = [r[0] for r in conc_rows]

            final_results.append(SearchResult(
                doc_id=doc_id,
                title=doc["title"],
                abstract=doc["abstract"],
                score=float(score),
                concepts=concepts,
                authors=authors
            ))

        return final_results
