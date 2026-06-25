"""
Memory Architecture: Semantic Memory
FAISS-backed knowledge store for documents, facts, and ingested content.
Provides semantic retrieval across all indexed documents.
"""

import logging
from typing import List, Dict, Any, Optional

from app.infrastructure.rag.rag_pipeline import RAGPipeline
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class SemanticMemory:
    """
    Long-term semantic knowledge store backed by FAISS.

    Stores and retrieves:
      - Ingested documents (PDF, text, markdown, HTML)
      - Fact snippets from verified claims
      - Knowledge base entries

    All retrieval is embedding-based (semantic similarity).
    """

    def __init__(self):
        # Use the global RAG pipeline (shared FAISS index)
        self._pipeline = RAGPipeline(index_name="semantic_memory")

    def store_document(self, file_path: str, filename: Optional[str] = None) -> Dict[str, Any]:
        """
        Ingest a document into semantic memory.

        Returns document metadata including chunk_count.
        """
        doc = self._pipeline.ingest_file(file_path, filename)
        logger.info(f"[SemanticMemory] Stored document '{doc.filename}' ({doc.chunk_count} chunks)")
        return doc.to_dict()

    def store_text(self, text: str, source_name: str = "knowledge") -> Dict[str, Any]:
        """Store raw text (e.g., a fact, a knowledge base entry) in semantic memory."""
        doc = self._pipeline.ingest_text(text, source_name)
        return doc.to_dict()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve semantically similar content for a query.

        Args:
            query: The search query.
            top_k: Number of results.
            document_id: Restrict to a specific document.

        Returns:
            List of chunk dicts with "text", "filename", "score", etc.
        """
        results = self._pipeline.retrieve(query, top_k=top_k, document_id=document_id)
        logger.info(f"[SemanticMemory] Retrieved {len(results)} results for: {query[:60]}")
        return results

    def get_stats(self) -> Dict[str, Any]:
        """Get semantic memory statistics."""
        return self._pipeline.get_stats()
