from __future__ import annotations

import logging
import os
from typing import Any

from innovation_graphrag.analysis.whitespace import score_whitespace, WhitespaceAnalyzer
from innovation_graphrag.generation.drafting import DraftingService, PatentDraft
from innovation_graphrag.retrieval.embedding import EmbeddingService
from innovation_graphrag.retrieval.hybrid import HybridRetriever
from innovation_graphrag.generation.llm import LLMService
from innovation_graphrag.api.models import (
    IngestResponse,
    LiteratureIngestRequest,
    PriorArtIngestRequest,
    WhitespaceAnalysisRequest,
    WhitespaceAnalysisResponse,
    DraftRequest,
    DraftResponse
)
from innovation_graphrag.ingestion.openalex import OpenAlexClient
from innovation_graphrag.ingestion.semanticscholar import SemanticScholarClient
from innovation_graphrag.ingestion.arxiv import ArxivClient
from innovation_graphrag.ingestion.patentsview import PatentsViewClient
from innovation_graphrag.ingestion.crossref import CrossrefClient
from innovation_graphrag.ingestion.parsers import OpenAlexWorkParser, SemanticScholarParser, ArxivParser, PatentsViewParser, CrossrefParser
from innovation_graphrag.ingestion.pipeline import run_parse_pipeline
from innovation_graphrag.storage.sqlite import SQLiteAdapter
from innovation_graphrag.storage.neo4j import Neo4jAdapter
import socket
from contextlib import closing

logger = logging.getLogger(__name__)

# Global Services
_embedder = EmbeddingService() # Load model once
_llm = LLMService()

# ... (rest of imports/defs)

def ingest_literature_service(payload: LiteratureIngestRequest) -> IngestResponse:
    adapter = get_upsert_adapter()
    # ... (source selection)
    
    # ... (inside try block)
        # Run Pipeline
        result = run_parse_pipeline(
            raw_records=raw_works,
            parser=parser,
            upsert_adapter=adapter,
            embedding_service=_embedder
        )
    # ...
    
def draft_provisional_service(payload: DraftRequest) -> DraftResponse:
    adapter = get_upsert_adapter()
    retriever = HybridRetriever(adapter, _embedder)
    
    try:
        # 1. Retrieve Context
        hits = retriever.search(payload.idea, limit=5)
        context_dicts = [
            {"title": h.title, "abstract": h.abstract, "concepts": h.concepts} 
            for h in hits
        ]
        
        # 2. LLM Generation
        llm_content = _llm.generate_draft_content(payload.idea, context_dicts)
        
        # 3. Fallback/Structure
        # If LLM fails or returns partial, DraftingService can fill gaps or formatted object
        # For now, let's map LLM dict to PatentDraft object
        
        draft = PatentDraft(
            title=llm_content.get("title", f"System for {payload.idea}"),
            abstract=llm_content.get("abstract", ""),
            background=llm_content.get("background", ""),
            summary=llm_content.get("summary", ""),
            detailed_description=llm_content.get("detailed_description", ""),
            claims=llm_content.get("claims", [])
        )
        
        return DraftResponse(draft=draft.to_dict(), status="generated")
    except Exception as e:
        logger.exception("Draft generation failed")
        return DraftResponse(draft={}, status=f"failed: {str(e)}")
    finally:
        if hasattr(adapter, 'close'):
            adapter.close()

from innovation_graphrag.ingestion.semanticscholar import SemanticScholarClient
from innovation_graphrag.ingestion.arxiv import ArxivClient
from innovation_graphrag.ingestion.patentsview import PatentsViewClient
from innovation_graphrag.ingestion.crossref import CrossrefClient
from innovation_graphrag.ingestion.parsers import OpenAlexWorkParser, SemanticScholarParser, ArxivParser, PatentsViewParser, CrossrefParser
from innovation_graphrag.ingestion.pipeline import run_parse_pipeline
from innovation_graphrag.storage.sqlite import SQLiteAdapter
from innovation_graphrag.storage.neo4j import Neo4jAdapter
import socket
from contextlib import closing

logger = logging.getLogger(__name__)

def _tcp_check(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with closing(socket.create_connection((host, port), timeout=timeout)):
            return True
    except OSError:
        return False

def get_upsert_adapter():
    neo4j_host = os.getenv("NEO4J_HOST", "localhost")
    neo4j_port = int(os.getenv("NEO4J_BOLT_PORT", "7687"))
    
    if _tcp_check(neo4j_host, neo4j_port):
        neo4j_uri = f"bolt://{neo4j_host}:{neo4j_port}"
        neo4j_auth = (
            os.getenv("NEO4J_USER", "neo4j"),
            os.getenv("NEO4J_PASSWORD", "neo4j_dev_password")
        )
        logger.info(f"Using Neo4j adapter at {neo4j_uri}")
        return Neo4jAdapter(uri=neo4j_uri, auth=neo4j_auth)
    
    logger.warning("Neo4j not reachable, falling back to SQLite adapter")
    return SQLiteAdapter(db_path="innovation_graphrag.db")


def get_graph_stats() -> dict[str, int]:
    adapter = get_upsert_adapter()
    stats = {"documents": 0, "authors": 0, "concepts": 0}
    
    if isinstance(adapter, SQLiteAdapter):
        try:
            with adapter._conn:
                row_doc = adapter._conn.execute("SELECT count(*) FROM documents").fetchone()
                row_auth = adapter._conn.execute("SELECT count(*) FROM authors").fetchone()
                row_concept = adapter._conn.execute("SELECT count(*) FROM concepts").fetchone()
                stats["documents"] = row_doc[0]
                stats["authors"] = row_auth[0]
                stats["concepts"] = row_concept[0]
        except Exception as e:
            logger.error(f"Failed to get stats from SQLite: {e}")
    # Neo4j stats implementation would go here (using cypher count)
    
    if hasattr(adapter, 'close'):
        adapter.close()
        
    return stats


def ingest_literature_service(payload: LiteratureIngestRequest) -> IngestResponse:
    adapter = get_upsert_adapter()
    ingested_count = 0
    source_type = f"literature:{payload.source}"

    try:
        raw_works = []
        parser = None
        
        if payload.source == "openalex":
            client = OpenAlexClient()
            parser = OpenAlexWorkParser()
            filter_expr = f"default.search:{payload.query.strip()}"
            raw_works = list(client.iter_works(
                filter_expr=filter_expr,
                per_page=min(payload.max_results, 100),
                max_results=payload.max_results,
                select_fields=[
                    "id",
                    "display_name",
                    "doi",
                    "publication_year",
                    "cited_by_count",
                    "type",
                    "abstract_inverted_index",
                    "authorships",
                    "concepts",
                    "primary_location"
                ],
            ))
        elif payload.source == "semanticscholar":
            client = SemanticScholarClient()
            parser = SemanticScholarParser()
            raw_works = client.search_papers(
                query=payload.query.strip(),
                limit=payload.max_results
            )
        elif payload.source == "arxiv":
            client = ArxivClient()
            parser = ArxivParser()
            raw_works = client.search(
                query=f"all:{payload.query.strip()}",
                max_results=payload.max_results
            )
        elif payload.source == "patentsview":
            client = PatentsViewClient()
            parser = PatentsViewParser()
            raw_works = client.search_patents(
                query=payload.query.strip(),
                per_page=payload.max_results
            )
        elif payload.source == "crossref":
            client = CrossrefClient()
            parser = CrossrefParser()
            raw_works = client.search_works(
                query=payload.query.strip(),
                rows=payload.max_results
            )

        if not raw_works:
            if hasattr(adapter, 'close'):
                adapter.close()
            return IngestResponse(
                source_type=source_type,
                status="accepted",
                ingested_count=0
            )

        # Run Pipeline
        result = run_parse_pipeline(
            raw_records=raw_works,
            parser=parser,
            upsert_adapter=adapter,
            embedding_service=_embedder
        )
        ingested_count = len(result.documents)
            
    except Exception as e:
        logger.exception(f"Ingestion failed for {payload.source}")
        return IngestResponse(
            source_type=source_type,
            status="failed",
            ingested_count=ingested_count,
            message=str(e)
        )
    finally:
        if hasattr(adapter, 'close'):
            adapter.close()

    return IngestResponse(
        source_type=source_type,
        status="accepted",
        ingested_count=ingested_count,
    )


def ingest_prior_art_service(payload: PriorArtIngestRequest) -> IngestResponse:
    return IngestResponse(
        source_type="prior-art",
        status="accepted",
        ingested_count=payload.max_results,
    )


def analyze_whitespace_service(payload: WhitespaceAnalysisRequest) -> WhitespaceAnalysisResponse:
    # Use real Analyzer if possible, otherwise fallback to heuristic function
    adapter = get_upsert_adapter()
    analyzer = WhitespaceAnalyzer(adapter)
    
    # We ignore the payload values for the real analysis, as we query the DB
    # But to respect the contract if user provides specific weights, we might combine them.
    # For now, let's run the real analysis on the "topic" implicitly defined by the DB content
    # In a full version, payload would contain a topic query string to filter the graph.
    
    metrics = analyzer.analyze("implicit_topic")
    
    if hasattr(adapter, 'close'):
        adapter.close()

    return WhitespaceAnalysisResponse(
        whitespace_score=metrics.whitespace_score,
        priority=metrics.priority,
        metrics={
            "science_momentum": metrics.science_momentum,
            "patent_crowding": metrics.patent_crowding,
            "translation_gap": metrics.translation_gap,
            "feasibility": metrics.feasibility,
            "risk": metrics.risk
        }
    )

def draft_provisional_service(payload: DraftRequest) -> DraftResponse:
    adapter = get_upsert_adapter()
    drafter = DraftingService(adapter)
    
    try:
        # We pass empty dict for whitespace context for now, or we could run analysis first
        draft = drafter.generate_draft(payload.idea, {})
        return DraftResponse(draft=draft.to_dict(), status="generated")
    except Exception as e:
        logger.exception("Draft generation failed")
        return DraftResponse(draft={}, status=f"failed: {str(e)}")
    finally:
        if hasattr(adapter, 'close'):
            adapter.close()
