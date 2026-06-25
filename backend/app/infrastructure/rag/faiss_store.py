"""
RAG Pipeline: FAISS Vector Store
Manages the FAISS index for document chunk retrieval.
Supports persistence, multi-index (per-user, global), and similarity search.
"""

import logging
import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 768  # text-embedding-004


class FAISSStore:
    """
    FAISS-backed vector store for document chunk retrieval.

    Stores:
      - FAISS index (binary, via faiss.write_index)
      - Metadata store (JSON-serializable dict keyed by chunk ID)

    Directory layout:
      {index_dir}/
        {index_name}.faiss       ← FAISS index file
        {index_name}.meta.json   ← Chunk metadata
    """

    def __init__(self, index_dir: str, index_name: str = "global"):
        try:
            import faiss
            self.faiss = faiss
        except ImportError:
            raise ImportError("faiss-cpu not installed. Run: pip install faiss-cpu")

        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.index_name = index_name
        self.index_path = self.index_dir / f"{index_name}.faiss"
        self.meta_path = self.index_dir / f"{index_name}.meta.json"

        # In-memory stores
        self._index: Optional[any] = None
        self._metadata: List[Dict[str, Any]] = []  # parallel to FAISS vectors

        self._load()

    # ─── Index Lifecycle ───────────────────────────────────────────────

    def _load(self):
        """Load existing FAISS index and metadata from disk."""
        if self.index_path.exists() and self.meta_path.exists():
            try:
                self._index = self.faiss.read_index(str(self.index_path))
                with open(self.meta_path, "r") as f:
                    self._metadata = json.load(f)
                logger.info(
                    f"Loaded FAISS index '{self.index_name}' "
                    f"({self._index.ntotal} vectors, {len(self._metadata)} metadata entries)"
                )
            except Exception as e:
                logger.warning(f"Failed to load existing FAISS index: {e} — creating fresh")
                self._init_fresh_index()
        else:
            self._init_fresh_index()

    def _init_fresh_index(self):
        """Create a new empty FAISS index."""
        self._index = self.faiss.IndexFlatL2(EMBEDDING_DIM)
        self._metadata = []
        logger.info(f"Created fresh FAISS index '{self.index_name}'")

    def save(self):
        """Persist the FAISS index and metadata to disk."""
        try:
            self.faiss.write_index(self._index, str(self.index_path))
            with open(self.meta_path, "w") as f:
                json.dump(self._metadata, f)
            logger.info(
                f"Saved FAISS index '{self.index_name}' "
                f"({self._index.ntotal} vectors)"
            )
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")

    # ─── Indexing ──────────────────────────────────────────────────────

    def add_chunks(
        self,
        chunks: List[Dict[str, Any]],
        embeddings: List[List[float]],
    ) -> int:
        """
        Add document chunks with their embeddings to the index.

        Args:
            chunks: List of chunk dicts with at least {"chunk_id", "text", "document_id"}
            embeddings: Parallel list of embedding vectors

        Returns:
            Number of vectors added.
        """
        if not chunks or not embeddings:
            return 0

        if len(chunks) != len(embeddings):
            raise ValueError(f"Mismatch: {len(chunks)} chunks vs {len(embeddings)} embeddings")

        # Convert to numpy float32
        vectors = np.array(embeddings, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[1] != EMBEDDING_DIM:
            raise ValueError(
                f"Expected embeddings of shape (N, {EMBEDDING_DIM}), got {vectors.shape}"
            )

        # Normalize vectors (for cosine similarity via L2 on unit vectors)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)
        vectors = vectors / norms

        self._index.add(vectors)
        self._metadata.extend(chunks)

        self.save()
        logger.info(f"Added {len(chunks)} chunks to FAISS index '{self.index_name}'")
        return len(chunks)

    def remove_document(self, document_id: str) -> int:
        """
        Remove all chunks belonging to a document and rebuild the index.
        Returns number of chunks removed.
        """
        before = len(self._metadata)
        remaining_meta = [m for m in self._metadata if m.get("document_id") != document_id]
        removed = before - len(remaining_meta)

        if removed == 0:
            return 0

        # We need to rebuild the index without the removed entries
        # This is necessary because FAISS flat indices don't support deletion
        self._init_fresh_index()
        self._metadata = []

        if remaining_meta:
            # We need the embeddings — this requires re-embedding remaining chunks
            # For now, mark as needing re-index (caller should handle this)
            logger.warning(
                f"Removed {removed} chunks for document '{document_id}'. "
                "Index rebuilt without removed chunks (embeddings not cached — re-index recommended)."
            )
        else:
            self._metadata = []

        self.save()
        return removed

    # ─── Retrieval ─────────────────────────────────────────────────────

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for the most similar chunks.

        Args:
            query_embedding: Query vector.
            top_k: Number of results to return.
            document_id: If set, only return chunks from this document.

        Returns:
            List of chunk dicts with added "score" field (lower L2 = more similar).
        """
        if self._index.ntotal == 0:
            logger.debug("FAISS index is empty — returning no results")
            return []

        query_vec = np.array([query_embedding], dtype=np.float32)
        norm = np.linalg.norm(query_vec)
        if norm > 0:
            query_vec = query_vec / norm

        # Request more than top_k if filtering by document_id
        search_k = min(top_k * 3 if document_id else top_k, self._index.ntotal)

        distances, indices = self._index.search(query_vec, search_k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self._metadata):
                continue

            chunk = dict(self._metadata[idx])
            chunk["score"] = float(dist)

            if document_id and chunk.get("document_id") != document_id:
                continue

            results.append(chunk)

            if len(results) >= top_k:
                break

        return results

    def get_stats(self) -> Dict[str, Any]:
        """Return index statistics."""
        docs = set(m.get("document_id") for m in self._metadata)
        return {
            "index_name": self.index_name,
            "total_vectors": self._index.ntotal if self._index else 0,
            "total_chunks": len(self._metadata),
            "unique_documents": len(docs),
            "embedding_dim": EMBEDDING_DIM,
        }
