"""
Chunk Service — Semantic Chunking with Recursive Fallback
Splits transcripts into semantically coherent chunks. Tries semantic boundaries first
(sentence endings, topic shifts), then falls back to recursive word-count-based chunking.
"""

import re
import logging
from typing import List, Dict, Any
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Sentence-ending patterns for semantic boundary detection
SENTENCE_ENDINGS = re.compile(r'[.!?]+[\s]')
# Topic shift indicators
TOPIC_SHIFTS = re.compile(
    r'\b(however|meanwhile|furthermore|in addition|on the other hand|'
    r'moving on|next|another|also|but|so|now|anyway|alright|okay)\b',
    re.IGNORECASE,
)


class ChunkService:
    def __init__(
        self,
        chunk_size_words: int = None,
        overlap_words: int = None,
    ):
        self.chunk_size = chunk_size_words or settings.CHUNK_SIZE_WORDS
        self.overlap = overlap_words or settings.CHUNK_OVERLAP_WORDS

    def chunk_transcript(
        self, transcript: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Split a timestamped transcript into chunks using semantic boundaries.
        Falls back to recursive word-count chunking if semantic chunking fails.

        Args:
            transcript: List of {"text": str, "start_time": float}

        Returns:
            List of {"chunk_text": str, "start_time": float}
        """
        if not transcript:
            return []

        # Try semantic chunking first
        try:
            chunks = self._semantic_chunk(transcript)
            if chunks and len(chunks) >= 1:
                logger.info(f"Semantic chunking produced {len(chunks)} chunks")
                return chunks
        except Exception as e:
            logger.warning(f"Semantic chunking failed, falling back to recursive: {e}")

        # Fallback to recursive word-count chunking
        chunks = self._recursive_chunk(transcript)
        logger.info(f"Recursive chunking produced {len(chunks)} chunks")
        return chunks

    def _semantic_chunk(
        self, transcript: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Semantic chunking: groups transcript segments into chunks based on
        sentence boundaries and topic shift indicators, respecting max chunk size.
        """
        # Build full text with timestamp mapping
        segments: List[Dict[str, Any]] = []
        for seg in transcript:
            text = seg["text"].strip()
            if text:
                segments.append({
                    "text": text,
                    "start_time": seg["start_time"],
                    "word_count": len(text.split()),
                })

        if not segments:
            return []

        chunks: List[Dict[str, Any]] = []
        current_texts: List[str] = []
        current_word_count = 0
        chunk_start_time = segments[0]["start_time"]

        for seg in segments:
            seg_words = seg["word_count"]

            # If adding this segment exceeds max chunk size, check for a natural break
            if current_word_count + seg_words > self.chunk_size and current_texts:
                # Try to find a sentence boundary in the accumulated text
                full_text = " ".join(current_texts)

                # Split at last sentence boundary within limit
                split_text, remainder = self._split_at_boundary(full_text, self.chunk_size)

                if split_text.strip():
                    chunks.append({
                        "chunk_text": split_text.strip(),
                        "start_time": round(chunk_start_time, 2),
                    })

                # Start new chunk with remainder + current segment
                if remainder.strip():
                    current_texts = [remainder.strip(), seg["text"]]
                    current_word_count = len(remainder.split()) + seg_words
                else:
                    current_texts = [seg["text"]]
                    current_word_count = seg_words
                chunk_start_time = seg["start_time"]
            else:
                # Check for topic shift mid-segment
                if (current_word_count > self.chunk_size * 0.5
                        and current_texts
                        and TOPIC_SHIFTS.match(seg["text"])):
                    # Topic shift detected — flush current chunk
                    chunks.append({
                        "chunk_text": " ".join(current_texts).strip(),
                        "start_time": round(chunk_start_time, 2),
                    })
                    current_texts = [seg["text"]]
                    current_word_count = seg_words
                    chunk_start_time = seg["start_time"]
                else:
                    current_texts.append(seg["text"])
                    current_word_count += seg_words

        # Flush remaining text
        if current_texts:
            chunks.append({
                "chunk_text": " ".join(current_texts).strip(),
                "start_time": round(chunk_start_time, 2),
            })

        return chunks

    def _split_at_boundary(self, text: str, max_words: int) -> tuple:
        """
        Split text at the last sentence boundary within max_words limit.
        Returns (before_boundary, after_boundary).
        """
        words = text.split()
        if len(words) <= max_words:
            return text, ""

        # Take up to max_words and find the last sentence ending
        target_text = " ".join(words[:max_words])
        matches = list(SENTENCE_ENDINGS.finditer(target_text))

        if matches:
            # Split at last sentence boundary
            last_match = matches[-1]
            split_pos = last_match.end()
            return target_text[:split_pos].strip(), target_text[split_pos:].strip() + " " + " ".join(words[max_words:])

        # No sentence boundary found — split at word boundary
        return target_text, " ".join(words[max_words:])

    def _recursive_chunk(
        self, transcript: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Fallback: recursive word-count-based chunking with overlap.
        """
        # Flatten into (word, start_time) pairs
        word_tokens: List[tuple] = []
        for segment in transcript:
            words = segment["text"].split()
            for word in words:
                word_tokens.append((word, segment["start_time"]))

        chunks = []
        i = 0
        while i < len(word_tokens):
            end = min(i + self.chunk_size, len(word_tokens))
            chunk_words = [w for w, _ in word_tokens[i:end]]
            chunk_text = " ".join(chunk_words)
            start_time = word_tokens[i][1]

            chunks.append({
                "chunk_text": chunk_text,
                "start_time": round(start_time, 2),
            })

            step = max(1, self.chunk_size - self.overlap)
            i += step

        return chunks
