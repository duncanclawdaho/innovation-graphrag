from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from neo4j import GraphDatabase, Driver, Session

from innovation_graphrag.ingestion.models import CanonicalDocument

logger = logging.getLogger(__name__)


@dataclass
class Neo4jAdapter:
    uri: str
    auth: tuple[str, str] | None = None
    database: str = "neo4j"
    _driver: Driver | None = None

    def __post_init__(self) -> None:
        if not self._driver:
            self.connect()

    def connect(self) -> None:
        if self._driver:
            return
        self._driver = GraphDatabase.driver(self.uri, auth=self.auth)

    def close(self) -> None:
        if self._driver:
            self._driver.close()
            self._driver = None

    def upsert(self, document: CanonicalDocument) -> None:
        if not self._driver:
            self.connect()
        
        with self._driver.session(database=self.database) as session:
            session.execute_write(self._upsert_document_tx, document)

    def _upsert_document_tx(self, tx: Any, doc: CanonicalDocument) -> None:
        # Create Document Node
        doc_query = """
        MERGE (d:Document {id: $doc_id})
        SET d.type = $doc_type,
            d.title = $title,
            d.pub_date = date($pub_date),
            d.source = $source,
            d.abstract = $abstract,
            d.doi = $doi,
            d.updated_at = datetime()
        """
        tx.run(
            doc_query,
            doc_id=doc.doc_id,
            doc_type=doc.doc_type,
            title=doc.title,
            pub_date=doc.pub_date,
            source=doc.source,
            abstract=doc.abstract,
            doi=doc.identifiers.doi
        )

        # Create Authors and Relationships
        for author in doc.authors:
            # Create Author Node
            # Use specific ID if available (e.g. OpenAlex ID), otherwise hash name or use name as ID fallback
            # Here we prefer explicit ID if present, else fallback to name-based ID or just name
            author_id = author.id if author.id else f"name:{author.name}"
            
            author_query = """
            MERGE (a:Author {id: $author_id})
            SET a.name = $name
            MERGE (a)-[:AUTHORED]->(d:Document {id: $doc_id})
            """
            tx.run(author_query, author_id=author_id, name=author.name, doc_id=doc.doc_id)

            # Create Affiliations
            for affiliation in author.affiliations:
                # Simple affiliation string for now
                aff_query = """
                MERGE (i:Institution {name: $name})
                MERGE (a:Author {id: $author_id})-[:AFFILIATED_WITH]->(i)
                """
                tx.run(aff_query, name=affiliation, author_id=author_id)

        # Create Concepts
        for concept in doc.concepts:
            concept_query = """
            MERGE (c:Concept {id: $concept_id})
            SET c.name = $name
            MERGE (d:Document {id: $doc_id})-[:HAS_CONCEPT {score: $score}]->(c)
            """
            tx.run(
                concept_query,
                concept_id=concept.id,
                name=concept.display_name,
                doc_id=doc.doc_id,
                score=concept.score
            )
