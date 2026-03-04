from __future__ import annotations

import logging
import json
import numpy as np
from typing import list
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

class EmbeddingService:
    _model: SentenceTransformer | None = None
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_text(self, text: str) -> list[float]:
        if not text.strip():
            return []
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        valid_texts = [t for t in texts if t.strip()]
        if not valid_texts:
            return []
        embeddings = self.model.encode(valid_texts, convert_to_numpy=True)
        return embeddings.tolist()
