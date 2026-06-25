"""
RAG Pipeline: Gemini Embedder
Generates text embeddings using Google's text-embedding-004 model.
Supports batch processing for performance.
"""

import logging
import time
from typing import List, Optional
import google.generativeai as genai
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

EMBEDDING_MODEL = "models/text-embedding-004"
BATCH_SIZE = 100          # Gemini supports up to 100 embeddings per batch
EMBEDDING_DIM = 768       # text-embedding-004 output dimension
RATE_LIMIT_DELAY = 0.5    # seconds between batch calls


class GeminiEmbedder:
    """
    Generates embeddings using Gemini text-embedding-004.
    Handles batching, retries, and rate limiting.
    """

    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._model = EMBEDDING_MODEL
        self.embedding_dim = EMBEDDING_DIM

    def embed_text(self, text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> List[float]:
        """
        Embed a single text string.

        Args:
            text: The text to embed.
            task_type: One of RETRIEVAL_DOCUMENT, RETRIEVAL_QUERY, SEMANTIC_SIMILARITY

        Returns:
            List of floats (768 dims for text-embedding-004)
        """
        if not text or not text.strip():
            return [0.0] * self.embedding_dim

        try:
            result = genai.embed_content(
                model=self._model,
                content=text.strip()[:8192],  # API limit
                task_type=task_type,
            )
            return result["embedding"]
        except Exception as e:
            logger.error(f"Embedding failed for text snippet: {e}")
            return [0.0] * self.embedding_dim

    def embed_batch(
        self,
        texts: List[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
    ) -> List[List[float]]:
        """
        Embed a list of texts in batches.

        Args:
            texts: List of strings to embed.
            task_type: Embedding task type.

        Returns:
            List of embedding vectors, same length as input.
        """
        if not texts:
            return []

        embeddings = []
        total = len(texts)

        for start in range(0, total, BATCH_SIZE):
            batch = texts[start : start + BATCH_SIZE]
            batch_embeddings = self._embed_batch_with_retry(batch, task_type)
            embeddings.extend(batch_embeddings)

            logger.info(
                f"Embedded batch {start//BATCH_SIZE + 1}/{(total + BATCH_SIZE - 1)//BATCH_SIZE} "
                f"({len(batch)} texts)"
            )

            # Rate limiting between batches
            if start + BATCH_SIZE < total:
                time.sleep(RATE_LIMIT_DELAY)

        return embeddings

    def embed_query(self, query: str) -> List[float]:
        """Embed a search/query string (uses RETRIEVAL_QUERY task type)."""
        return self.embed_text(query, task_type="RETRIEVAL_QUERY")

    def _embed_batch_with_retry(
        self,
        texts: List[str],
        task_type: str,
        max_retries: int = 3,
    ) -> List[List[float]]:
        """Embed a batch with exponential backoff retry."""
        clean_texts = [t.strip()[:8192] if t and t.strip() else " " for t in texts]

        for attempt in range(max_retries):
            try:
                # Gemini batch embedding
                result = genai.embed_content(
                    model=self._model,
                    content=clean_texts,
                    task_type=task_type,
                )

                # Result may be a single embedding or a list
                embeddings = result.get("embedding", [])
                if isinstance(embeddings[0], (int, float)):
                    # Single embedding returned (when batch=1)
                    embeddings = [embeddings]

                # Pad if needed
                while len(embeddings) < len(texts):
                    embeddings.append([0.0] * self.embedding_dim)

                return embeddings

            except Exception as e:
                wait = 2 ** attempt
                logger.warning(
                    f"Batch embedding attempt {attempt+1}/{max_retries} failed: {e}. "
                    f"Retrying in {wait}s..."
                )
                time.sleep(wait)

        # All retries failed — return zero vectors
        logger.error(f"All {max_retries} batch embedding attempts failed")
        return [[0.0] * self.embedding_dim] * len(texts)
