"""
Identifier Service
Classifies incoming user requests to determine the appropriate processing pipeline.

Responsibilities:
- Detect YouTube URLs → YOUTUBE_ANALYSIS
- Detect explicit claim statements → CLAIM_ANALYSIS
- Detect file uploads → EVIDENCE_UPLOAD
- Detect combinations → MIXED
- Default → NORMAL_QUERY
"""

import re
import logging
from typing import Optional, List
from app.core.enums import RequestType

logger = logging.getLogger(__name__)

# YouTube URL patterns
YT_PATTERNS = [
    re.compile(r"(?:https?://)?(?:www\.)?youtube\.com/watch\?v=[a-zA-Z0-9_-]{11}"),
    re.compile(r"(?:https?://)?youtu\.be/[a-zA-Z0-9_-]{11}"),
    re.compile(r"(?:https?://)?(?:www\.)?youtube\.com/embed/[a-zA-Z0-9_-]{11}"),
    re.compile(r"(?:https?://)?(?:www\.)?youtube\.com/shorts/[a-zA-Z0-9_-]{11}"),
]

# Claim indicator phrases
CLAIM_INDICATORS = [
    "is this true",
    "fact check",
    "fact-check",
    "verify this",
    "is it true that",
    "check this claim",
    "is this accurate",
    "debunk",
    "true or false",
    "can you verify",
    "check if",
]


class IdentifierService:
    """Classifies incoming requests into processing types."""

    def classify(
        self,
        content: str,
        has_attachments: bool = False,
    ) -> RequestType:
        """
        Classify a user message into a RequestType.

        Args:
            content: The user's message text
            has_attachments: Whether the message includes file uploads

        Returns:
            RequestType enum value
        """
        has_youtube = self._contains_youtube_url(content)
        has_claim_request = self._contains_claim_indicators(content)

        # Count how many types are present
        types_found = sum([has_youtube, has_claim_request, has_attachments])

        if types_found >= 2:
            return RequestType.MIXED

        if has_youtube:
            return RequestType.YOUTUBE_ANALYSIS

        if has_claim_request:
            return RequestType.CLAIM_ANALYSIS

        if has_attachments:
            return RequestType.EVIDENCE_UPLOAD

        return RequestType.NORMAL_QUERY

    def extract_youtube_url(self, content: str) -> Optional[str]:
        """Extract the first YouTube URL from text."""
        for pattern in YT_PATTERNS:
            match = pattern.search(content)
            if match:
                return match.group(0)
        return None

    def extract_all_youtube_urls(self, content: str) -> List[str]:
        """Extract all YouTube URLs from text."""
        urls = []
        for pattern in YT_PATTERNS:
            urls.extend(pattern.findall(content))
        return list(set(urls))

    def _contains_youtube_url(self, content: str) -> bool:
        """Check if text contains a YouTube URL."""
        return any(pattern.search(content) for pattern in YT_PATTERNS)

    def _contains_claim_indicators(self, content: str) -> bool:
        """Check if text contains phrases indicating a claim to verify."""
        lower_content = content.lower()
        return any(indicator in lower_content for indicator in CLAIM_INDICATORS)
