"""
Domain Entity: Document
Represents an ingested document (PDF, text, markdown, HTML).
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class DocumentType(str, Enum):
    PDF = "pdf"
    TEXT = "text"
    MARKDOWN = "markdown"
    HTML = "html"
    YOUTUBE_TRANSCRIPT = "youtube_transcript"
    UNKNOWN = "unknown"


@dataclass
class DocumentChunk:
    """A chunk of a document with its embedding."""
    chunk_id: str
    document_id: str
    text: str
    start_char: int
    end_char: int
    page_number: Optional[int] = None
    embedding: Optional[list] = None

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "text": self.text,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "page_number": self.page_number,
        }


@dataclass
class IngestedDocument:
    """A fully processed document ready for RAG retrieval."""
    document_id: str
    filename: str
    document_type: DocumentType
    raw_text: str
    chunks: list = field(default_factory=list)  # List[DocumentChunk]
    chunk_count: int = 0
    faiss_indexed: bool = False
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "document_id": self.document_id,
            "filename": self.filename,
            "document_type": self.document_type.value,
            "chunk_count": self.chunk_count,
            "faiss_indexed": self.faiss_indexed,
            "metadata": self.metadata,
        }
