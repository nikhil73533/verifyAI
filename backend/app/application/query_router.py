"""
Application Layer: Query Router
Classifies incoming queries and routes them to the appropriate handler.

Routes:
  CLAIM_VERIFICATION → Verification Engine
  KNOWLEDGE_QUERY    → RAG retrieval
  DOCUMENT_QUERY     → RAG + Document Retrieval
  CONVERSATIONAL     → Direct LLM
  YOUTUBE_ANALYSIS   → YouTube Pipeline
"""

import logging
import re
from enum import Enum
from typing import Tuple

logger = logging.getLogger(__name__)

# URL patterns
YOUTUBE_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)[\w\-]{11}",
    re.IGNORECASE,
)

# Claim verification indicators
CLAIM_PATTERNS = [
    r"\bverif(?:y|ied|ication)\b",
    r"\bfact.?check\b",
    r"\bcheck\s+(?:if|whether|that|this)\b",
    r"\bis\s+it\s+true\b",
    r"\bdebunk\b",
    r"\bprove\b",
    r"\bdisprove\b",
    r"\bclaim\b",
    r"\bassert(?:ion)?\b",
    r"\bstatement\b",
    r"\balleg(?:e|ed|ation)\b",
    r"\btrue\s+or\s+false\b",
]

# Document query indicators
DOCUMENT_PATTERNS = [
    r"\b(?:in|from|according\s+to)\s+(?:the\s+)?(?:document|pdf|file|paper|report)\b",
    r"\bwhat\s+does\s+(?:the\s+)?(?:document|pdf|file)\s+say\b",
    r"\bsummarize\s+(?:the\s+)?(?:document|pdf|file)\b",
    r"\bsearch\s+(?:the\s+)?document\b",
    r"\bfind\s+in\s+(?:the\s+)?(?:document|pdf)\b",
]

# Knowledge query indicators
KNOWLEDGE_PATTERNS = [
    r"\bwhat\s+is\b",
    r"\bwho\s+is\b",
    r"\bwhen\s+(?:did|was|were|is)\b",
    r"\bwhere\s+(?:did|was|were|is)\b",
    r"\bhow\s+(?:does|did|many|much|long|often)\b",
    r"\bexplain\b",
    r"\bdefine\b",
    r"\bdescribe\b",
    r"\btell\s+me\s+about\b",
    r"\bwhat\s+are\b",
]


class QueryType(str, Enum):
    CLAIM_VERIFICATION = "claim_verification"
    KNOWLEDGE_QUERY = "knowledge_query"
    DOCUMENT_QUERY = "document_query"
    CONVERSATIONAL = "conversational"
    YOUTUBE_ANALYSIS = "youtube_analysis"


class QueryRouter:
    """
    Classifies a user query into one of the QueryType categories.
    Uses pattern matching + heuristics (no LLM needed for routing).
    """

    def route(self, query: str, has_attachments: bool = False) -> Tuple[QueryType, float]:
        """
        Classify a query.

        Returns:
            Tuple of (QueryType, confidence 0.0-1.0)
        """
        q_lower = query.lower().strip()

        # 1. YouTube analysis (highest priority)
        if YOUTUBE_PATTERN.search(query):
            return QueryType.YOUTUBE_ANALYSIS, 0.99

        # 2. Document query (if attachments or explicit doc reference)
        doc_score = sum(1 for p in DOCUMENT_PATTERNS if re.search(p, q_lower))
        if has_attachments and doc_score > 0:
            return QueryType.DOCUMENT_QUERY, 0.9
        if doc_score >= 2:
            return QueryType.DOCUMENT_QUERY, 0.8
        if has_attachments:
            return QueryType.DOCUMENT_QUERY, 0.7

        # 3. Claim verification
        claim_score = sum(1 for p in CLAIM_PATTERNS if re.search(p, q_lower))
        if claim_score >= 2:
            return QueryType.CLAIM_VERIFICATION, 0.9
        if claim_score == 1:
            return QueryType.CLAIM_VERIFICATION, 0.7

        # 4. Knowledge query
        knowledge_score = sum(1 for p in KNOWLEDGE_PATTERNS if re.search(p, q_lower))
        if knowledge_score >= 2:
            return QueryType.KNOWLEDGE_QUERY, 0.8
        if knowledge_score == 1:
            return QueryType.KNOWLEDGE_QUERY, 0.6

        # 5. Default to conversational
        return QueryType.CONVERSATIONAL, 0.5

    def extract_youtube_url(self, text: str) -> str | None:
        """Extract a YouTube URL from text."""
        match = YOUTUBE_PATTERN.search(text)
        if match:
            url = match.group(0)
            if not url.startswith("http"):
                url = "https://" + url
            return url
        return None
