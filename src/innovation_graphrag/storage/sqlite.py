from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from innovation_graphrag.ingestion.models import CanonicalDocument

logger = logging.getLogger(__name__)


@dataclass
class SQLiteAdapter:
    db_path: str = "innovation_graphrag.db"
    _conn: sqlite3.Connection | None = None

    def __post_init__(self) -> None:
        print(f"DEBUG: SQLite DB Path: {Path(self.db_path).resolve()}")
        self.connect()
        self._init_schema()

    def connect(self) -> None:
        if self._conn:
            return
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def _init_schema(self) -> None:
        if not self._conn:
            self.connect()
        
        with self._conn:
            self._conn.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    pub_date TEXT,
                    source TEXT,
                    abstract TEXT,
                    doi TEXT,
                    embedding TEXT,  -- JSON string of float array
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS authors (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL
                );
                
                -- ... (rest of schema remains same)


                CREATE TABLE IF NOT EXISTS concepts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL
                );
                
                CREATE TABLE IF NOT EXISTS institutions (
                    id TEXT PRIMARY KEY, -- usually name if no ID
                    name TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS authorships (
                    doc_id TEXT NOT NULL,
                    author_id TEXT NOT NULL,
                    PRIMARY KEY (doc_id, author_id),
                    FOREIGN KEY(doc_id) REFERENCES documents(id),
                    FOREIGN KEY(author_id) REFERENCES authors(id)
                );

                CREATE TABLE IF NOT EXISTS affiliations (
                    author_id TEXT NOT NULL,
                    institution_id TEXT NOT NULL,
                    doc_id TEXT NOT NULL, -- affiliation is context-specific to a document often
                    PRIMARY KEY (author_id, institution_id, doc_id),
                    FOREIGN KEY(author_id) REFERENCES authors(id),
                    FOREIGN KEY(institution_id) REFERENCES institutions(id),
                    FOREIGN KEY(doc_id) REFERENCES documents(id)
                );

                CREATE TABLE IF NOT EXISTS doc_concepts (
                    doc_id TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    score REAL,
                    PRIMARY KEY (doc_id, concept_id),
                    FOREIGN KEY(doc_id) REFERENCES documents(id),
                    FOREIGN KEY(concept_id) REFERENCES concepts(id)
                );
            """)

    def upsert(self, document: CanonicalDocument, embedding: list[float] | None = None) -> None:
        if not self._conn:
            self.connect()
        
        try:
            # Prepare embedding JSON
            emb_json = None
            if embedding:
                import json
                emb_json = json.dumps(embedding)

            # Upsert Document
            self._conn.execute(
                """
                INSERT OR REPLACE INTO documents (id, type, title, pub_date, source, abstract, doi, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document.doc_id,
                    document.doc_type,
                    document.title,
                    document.pub_date,
                    document.source,
                    document.abstract,
                    document.identifiers.doi,
                    emb_json
                )
            )

            # Upsert Authors & Relationships
            for author in document.authors:
                author_id = author.id if author.id else f"name:{author.name}"
                
                self._conn.execute(
                    "INSERT OR IGNORE INTO authors (id, name) VALUES (?, ?)",
                    (author_id, author.name)
                )
                
                self._conn.execute(
                    "INSERT OR IGNORE INTO authorships (doc_id, author_id) VALUES (?, ?)",
                    (document.doc_id, author_id)
                )

                # Upsert Affiliations
                for affiliation_name in author.affiliations:
                    # Using name as ID for now
                    inst_id = f"inst:{affiliation_name}"
                    self._conn.execute(
                        "INSERT OR IGNORE INTO institutions (id, name) VALUES (?, ?)",
                        (inst_id, affiliation_name)
                    )
                    
                    self._conn.execute(
                        "INSERT OR IGNORE INTO affiliations (author_id, institution_id, doc_id) VALUES (?, ?, ?)",
                        (author_id, inst_id, document.doc_id)
                    )

            # Upsert Concepts
            for concept in document.concepts:
                self._conn.execute(
                    "INSERT OR IGNORE INTO concepts (id, name) VALUES (?, ?)",
                    (concept.id, concept.display_name)
                )
                
                self._conn.execute(
                    "INSERT OR REPLACE INTO doc_concepts (doc_id, concept_id, score) VALUES (?, ?, ?)",
                    (document.doc_id, concept.id, concept.score)
                )
            
            self._conn.commit()
            print(f"DEBUG: Committed document {document.doc_id}")
        except Exception as e:
            print(f"DEBUG: Error upserting: {e}")
            raise
