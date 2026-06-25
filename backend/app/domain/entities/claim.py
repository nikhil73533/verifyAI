"""
Domain Entity: Claim
Pure Python dataclass — no DB or FastAPI imports.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class ClaimType(str, Enum):
    VERIFIABLE = "verifiable"
    ASSERTION = "assertion"
    STATEMENT = "statement"
    OPINION = "opinion"


class ClaimStatus(str, Enum):
    EXTRACTED = "extracted"      # Just extracted, not verified
    SELECTED = "selected"        # User selected for verification
    VERIFYING = "verifying"      # Verification in progress
    VERIFIED = "verified"        # Verification complete
    FAILED = "failed"            # Verification failed


@dataclass
class ExtractedClaim:
    """A claim extracted from source content — pre-verification."""
    id: str
    claim: str
    timestamp: Optional[float]
    source: str                  # e.g. "youtube:abc123", "pdf:doc.pdf", "text"
    category: str
    confidence: float            # Extraction confidence 0.0-1.0
    claim_type: ClaimType
    priority: int                # 1-5
    has_absolutist_language: bool = False
    check_approach: str = ""
    status: ClaimStatus = ClaimStatus.EXTRACTED

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "claim": self.claim,
            "timestamp": self.timestamp,
            "source": self.source,
            "category": self.category,
            "confidence": self.confidence,
            "claim_type": self.claim_type.value,
            "priority": self.priority,
            "has_absolutist_language": self.has_absolutist_language,
            "check_approach": self.check_approach,
            "status": self.status.value,
        }


@dataclass
class VerificationResult:
    """Result of verifying a single claim."""
    claim_id: str
    verdict: str
    confidence: float
    explanation: str
    sources: list = field(default_factory=list)
    reasoning: str = ""
    methodology: str = ""
    suggested_correction: Optional[str] = None
