"""
Memory Architecture: Episodic Memory
Stores past verification sessions for recall and context.
DB-backed via the existing Video/Claim models.
"""

import logging
import uuid
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class EpisodicMemory:
    """
    Retrieves past verification sessions and claim histories.
    Backed by the existing PostgreSQL database (Video, Claim, Source tables).

    Episodic memory enables:
      - "What did I verify before?" queries
      - Historical verdict lookup
      - Context injection from past similar verifications
    """

    def get_recent_sessions(
        self,
        db: Session,
        user_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get the most recent verification sessions.

        Returns list of session summaries with basic stats.
        """
        from app.db.models import Video, Claim

        query = (
            db.query(Video)
            .filter(Video.status == "COMPLETED")
            .order_by(Video.created_at.desc())
            .limit(limit)
        )

        sessions = []
        for video in query:
            claim_count = db.query(Claim).filter(Claim.video_id == video.id).count()
            sessions.append({
                "session_id": str(video.id),
                "source": video.youtube_url,
                "title": video.title,
                "trust_score": video.trust_score,
                "claim_count": claim_count,
                "created_at": video.created_at.isoformat() if video.created_at else None,
            })

        return sessions

    def get_past_verdicts_for_claim(
        self,
        claim_text: str,
        db: Session,
        similarity_threshold: float = 0.8,
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Find past verdicts for claims similar to the given claim text.
        Uses simple keyword overlap (exact FAISS similarity requires embedding).

        Returns list of past verdicts with context.
        """
        from app.db.models import Claim

        # Normalize search terms
        keywords = set(
            w.lower() for w in claim_text.split()
            if len(w) > 4  # Skip short words
        )
        if not keywords:
            return []

        all_claims = (
            db.query(Claim)
            .filter(Claim.verdict.isnot(None))
            .order_by(Claim.created_at.desc())
            .limit(500)
            .all()
        )

        scored = []
        for claim in all_claims:
            claim_words = set(
                w.lower() for w in claim.claim_text.split()
                if len(w) > 4
            )
            if not claim_words:
                continue

            overlap = len(keywords & claim_words)
            union = len(keywords | claim_words)
            jaccard = overlap / union if union > 0 else 0

            if jaccard >= similarity_threshold:
                scored.append({
                    "claim_text": claim.claim_text,
                    "verdict": claim.verdict,
                    "confidence": claim.confidence,
                    "explanation": claim.explanation,
                    "similarity": jaccard,
                    "category": claim.category,
                    "created_at": claim.created_at.isoformat() if claim.created_at else None,
                })

        # Sort by similarity descending
        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:limit]

    def summarize_session(
        self,
        session_id: str,
        db: Session,
    ) -> Optional[Dict[str, Any]]:
        """Get a complete summary of a past verification session."""
        from app.db.models import Video, Claim

        video = db.get(Video, uuid.UUID(session_id))
        if not video:
            return None

        claims = db.query(Claim).filter(Claim.video_id == video.id).all()

        verdict_counts: Dict[str, int] = {}
        for claim in claims:
            verdict_counts[claim.verdict or "Unknown"] = verdict_counts.get(claim.verdict or "Unknown", 0) + 1

        return {
            "session_id": session_id,
            "source": video.youtube_url,
            "title": video.title,
            "trust_score": video.trust_score,
            "methodology_summary": video.methodology_summary,
            "total_claims": len(claims),
            "verdict_distribution": verdict_counts,
            "claims": [
                {
                    "id": str(c.id),
                    "claim_text": c.claim_text,
                    "verdict": c.verdict,
                    "confidence": c.confidence,
                    "category": c.category,
                    "timestamp": c.timestamp,
                }
                for c in claims
            ],
        }
