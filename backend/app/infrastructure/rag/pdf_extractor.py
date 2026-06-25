"""
RAG Pipeline: PDF Extractor
Extracts text from PDF files using PyMuPDF (fitz).
Also handles HTML and Markdown parsing.
"""

import logging
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class PDFExtractor:
    """Extracts text from PDF files using PyMuPDF."""

    def extract(self, file_path: str) -> str:
        """
        Extract all text from a PDF file.

        Args:
            file_path: Absolute path to the PDF file.

        Returns:
            Extracted text as a single string with page breaks indicated.
        """
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise ImportError("PyMuPDF not installed. Run: pip install pymupdf")

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {file_path}")

        try:
            doc = fitz.open(str(path))
            pages = []
            for page_num, page in enumerate(doc, 1):
                text = page.get_text("text")
                if text.strip():
                    pages.append(f"[Page {page_num}]\n{text.strip()}")
            doc.close()

            full_text = "\n\n".join(pages)
            logger.info(f"Extracted {len(full_text)} chars from {len(pages)} pages in {path.name}")
            return full_text

        except Exception as e:
            logger.error(f"PDF extraction failed for {file_path}: {e}")
            raise

    def extract_with_metadata(self, file_path: str) -> dict:
        """
        Extract text along with PDF metadata.

        Returns:
            {"text": str, "page_count": int, "title": str, "author": str}
        """
        try:
            import fitz
        except ImportError:
            raise ImportError("PyMuPDF not installed.")

        path = Path(file_path)
        doc = fitz.open(str(path))
        metadata = doc.metadata or {}

        pages = []
        for page_num, page in enumerate(doc, 1):
            text = page.get_text("text")
            if text.strip():
                pages.append({"page": page_num, "text": text.strip()})

        doc.close()

        return {
            "text": "\n\n".join(p["text"] for p in pages),
            "pages": pages,
            "page_count": len(pages),
            "title": metadata.get("title", ""),
            "author": metadata.get("author", ""),
            "subject": metadata.get("subject", ""),
        }


class HTMLExtractor:
    """Extracts text from HTML content."""

    def extract(self, html_content: str) -> str:
        """Strip HTML tags and return clean text."""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")

            # Remove script/style elements
            for tag in soup(["script", "style", "meta", "head"]):
                tag.decompose()

            text = soup.get_text(separator="\n")
            # Clean up whitespace
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            return "\n".join(lines)
        except Exception as e:
            logger.warning(f"HTML extraction failed: {e} — falling back to regex")
            return re.sub(r"<[^>]+>", " ", html_content).strip()


class MarkdownExtractor:
    """Extracts plain text from Markdown content."""

    def extract(self, md_content: str) -> str:
        """Convert markdown to plain text."""
        try:
            import markdown
            from bs4 import BeautifulSoup
            html = markdown.markdown(md_content)
            soup = BeautifulSoup(html, "html.parser")
            return soup.get_text(separator="\n").strip()
        except Exception as e:
            logger.warning(f"Markdown extraction failed: {e} — stripping basic markers")
            # Fallback: strip common markdown syntax
            text = re.sub(r"^#{1,6}\s+", "", md_content, flags=re.MULTILINE)
            text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
            text = re.sub(r"\*([^*]+)\*", r"\1", text)
            text = re.sub(r"`[^`]+`", lambda m: m.group(0)[1:-1], text)
            text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
            return text.strip()
