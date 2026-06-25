"""
RAG Pipeline: Full Pipeline
Ingest → Chunk → Embed → FAISS → Retrieve

Handles PDF, text, markdown, HTML, and YouTube transcripts.
"""

import logging
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional

from app.infrastructure.rag.pdf_extractor import PDFExtractor, HTMLExtractor, MarkdownExtractor
from app.infrastructure.rag.embedder import GeminiEmbedder
from app.infrastructure.rag.faiss_store import FAISSStore
from app.domain.entities.document import DocumentType, DocumentChunk, IngestedDocument
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Chunking parameters
CHUNK_SIZE = 400          # characters per chunk
CHUNK_OVERLAP = 80        # characters overlap between chunks
MIN_CHUNK_LEN = 50        # minimum chunk length to include


class RAGPipeline:
    """
    Full RAG pipeline for document ingestion and retrieval.

    Usage:
        pipeline = RAGPipeline()
        doc = pipeline.ingest_file("/path/to/file.pdf")
        results = pipeline.retrieve("What is the main claim about climate?", top_k=5)
    """

    def __init__(self, index_name: str = "global"):
        self.pdf_extractor = PDFExtractor()
        self.html_extractor = HTMLExtractor()
        self.md_extractor = MarkdownExtractor()
        self.embedder = GeminiEmbedder()
        self.faiss = FAISSStore(
            index_dir=settings.FAISS_INDEX_DIR,
            index_name=index_name,
        )

    # ─── Ingestion ─────────────────────────────────────────────────────

    def ingest_file(self, file_path: str, filename: Optional[str] = None) -> IngestedDocument:
        """
        Full ingestion pipeline: File → Text → Chunks → Embeddings → FAISS

        Args:
            file_path: Absolute path to the file.
            filename: Optional display name (defaults to basename).

        Returns:
            IngestedDocument with metadata.
        """
        path = Path(file_path)
        filename = filename or path.name
        ext = path.suffix.lower()
        document_id = str(uuid.uuid4())

        # Step 1: Extract text
        doc_type, raw_text = self._extract_text(file_path, ext)

        if not raw_text.strip():
            logger.warning(f"No text extracted from {filename}")
            return IngestedDocument(
                document_id=document_id,
                filename=filename,
                document_type=doc_type,
                raw_text="",
                chunk_count=0,
                faiss_indexed=False,
            )

        # Step 2: Chunk
        chunks = self._chunk_text(raw_text, document_id)
        logger.info(f"Created {len(chunks)} chunks from {filename}")

        # Step 3: Embed
        chunk_texts = [c.text for c in chunks]
        embeddings = self.embedder.embed_batch(chunk_texts, task_type="RETRIEVAL_DOCUMENT")

        # Step 4: Store in FAISS
        chunk_dicts = [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "text": c.text,
                "start_char": c.start_char,
                "end_char": c.end_char,
                "page_number": c.page_number,
                "filename": filename,
                "document_type": doc_type.value,
            }
            for c in chunks
        ]
        self.faiss.add_chunks(chunk_dicts, embeddings)

        return IngestedDocument(
            document_id=document_id,
            filename=filename,
            document_type=doc_type,
            raw_text=raw_text,
            chunks=chunks,
            chunk_count=len(chunks),
            faiss_indexed=True,
            metadata={"ext": ext, "char_count": len(raw_text)},
        )

    def ingest_text(
        self,
        text: str,
        source_name: str = "text",
        doc_type: DocumentType = DocumentType.TEXT,
    ) -> IngestedDocument:
        """
        Ingest raw text directly (e.g., YouTube transcript, pasted content).
        """
        document_id = str(uuid.uuid4())

        if not text.strip():
            return IngestedDocument(
                document_id=document_id,
                filename=source_name,
                document_type=doc_type,
                raw_text="",
                chunk_count=0,
                faiss_indexed=False,
            )

        chunks = self._chunk_text(text, document_id)
        chunk_texts = [c.text for c in chunks]
        embeddings = self.embedder.embed_batch(chunk_texts, task_type="RETRIEVAL_DOCUMENT")

        chunk_dicts = [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "text": c.text,
                "start_char": c.start_char,
                "end_char": c.end_char,
                "filename": source_name,
                "document_type": doc_type.value,
            }
            for c in chunks
        ]
        self.faiss.add_chunks(chunk_dicts, embeddings)

        return IngestedDocument(
            document_id=document_id,
            filename=source_name,
            document_type=doc_type,
            raw_text=text,
            chunks=chunks,
            chunk_count=len(chunks),
            faiss_indexed=True,
        )

    # ─── Retrieval ─────────────────────────────────────────────────────

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the most relevant document chunks for a query.

        Args:
            query: Natural language query.
            top_k: Number of results.
            document_id: Optionally restrict to a specific document.

        Returns:
            List of chunk dicts with "score", "text", "filename", etc.
        """
        if not query.strip():
            return []

        query_embedding = self.embedder.embed_query(query)
        results = self.faiss.search(query_embedding, top_k=top_k, document_id=document_id)

        logger.info(f"RAG retrieved {len(results)} chunks for query: {query[:80]}")
        return results

    def get_stats(self) -> Dict[str, Any]:
        """Return pipeline statistics."""
        return self.faiss.get_stats()

    # ─── Internal ──────────────────────────────────────────────────────

    def _extract_text(self, file_path: str, ext: str) -> tuple:
        """Dispatch to the correct extractor based on file extension."""
        if ext == ".pdf":
            text = self.pdf_extractor.extract(file_path)
            return DocumentType.PDF, text
        elif ext in (".html", ".htm"):
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                html = f.read()
            text = self.html_extractor.extract(html)
            return DocumentType.HTML, text
        elif ext in (".md", ".markdown"):
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                md = f.read()
            text = self.md_extractor.extract(md)
            return DocumentType.MARKDOWN, text
        else:
            # Plain text (.txt, .csv, etc.)
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
            return DocumentType.TEXT, text

    def _chunk_text(self, text: str, document_id: str) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks for embedding.
        Uses sentence-aware splitting to avoid cutting mid-sentence.
        """
        import re

        # Split on sentence boundaries when possible
        sentence_endings = re.compile(r'(?<=[.!?])\s+')
        sentences = sentence_endings.split(text)

        chunks = []
        current_chunk = []
        current_len = 0
        start_char = 0
        char_offset = 0

        for sentence in sentences:
            sentence_len = len(sentence)

            if current_len + sentence_len > CHUNK_SIZE and current_chunk:
                # Emit current chunk
                chunk_text = " ".join(current_chunk)
                if len(chunk_text) >= MIN_CHUNK_LEN:
                    chunks.append(DocumentChunk(
                        chunk_id=str(uuid.uuid4()),
                        document_id=document_id,
                        text=chunk_text,
                        start_char=start_char,
                        end_char=start_char + len(chunk_text),
                    ))

                # Overlap: keep last ~CHUNK_OVERLAP chars worth of sentences
                overlap_text = ""
                overlap_sentences = []
                for s in reversed(current_chunk):
                    if len(overlap_text) + len(s) <= CHUNK_OVERLAP:
                        overlap_sentences.insert(0, s)
                        overlap_text = " ".join(overlap_sentences)
                    else:
                        break

                current_chunk = overlap_sentences
                current_len = len(" ".join(current_chunk))
                start_char = char_offset

            current_chunk.append(sentence)
            current_len += sentence_len + 1  # +1 for space
            char_offset += sentence_len + 1

        # Emit final chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            if len(chunk_text) >= MIN_CHUNK_LEN:
                chunks.append(DocumentChunk(
                    chunk_id=str(uuid.uuid4()),
                    document_id=document_id,
                    text=chunk_text,
                    start_char=start_char,
                    end_char=start_char + len(chunk_text),
                ))

        return chunks
