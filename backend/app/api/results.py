import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload
from app.db.database import get_db
from app.db.models import Video, Claim
from app.schemas.claim_schema import ResultsResponse, ClaimWithSources
from app.schemas.source_schema import SourceSchema
from app.schemas.video_schema import VideoInfo
from app.services.scoring_service import ScoringService

router = APIRouter()
scoring_svc = ScoringService()


@router.get("/results/{job_id}", response_model=ResultsResponse)
def get_results(job_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return full fact-check results for a completed job."""
    video: Video = (
        db.query(Video)
        .options(selectinload(Video.claims).selectinload(Claim.sources))
        .filter(Video.id == job_id)
        .first()
    )
    if not video:
        raise HTTPException(status_code=404, detail="Job not found.")
    if video.status != "COMPLETED":
        raise HTTPException(status_code=202, detail=f"Job status: {video.status}")

    claims_out = []
    verified_data = []
    for claim in sorted(video.claims, key=lambda c: (-(c.priority or 3), c.timestamp or 0)):
        sources_out = [SourceSchema.model_validate(s) for s in claim.sources]
        claims_out.append(
            ClaimWithSources(
                id=claim.id,
                video_id=claim.video_id,
                timestamp=claim.timestamp,
                claim_text=claim.claim_text,
                category=claim.category,
                priority=claim.priority,
                has_absolutist_language=claim.has_absolutist_language,
                check_approach=claim.check_approach,
                verdict=claim.verdict,
                confidence=claim.confidence,
                explanation=claim.explanation,
                methodology=claim.methodology,
                source_quality_summary=claim.source_quality_summary,
                language_flags=claim.language_flags,
                suggested_correction=claim.suggested_correction,
                review_verdict=claim.review_verdict,
                review_confidence=claim.review_confidence,
                review_notes=claim.review_notes,
                created_at=claim.created_at,
                sources=sources_out,
            )
        )

        # Gather scoring data
        scored_sources = claim.sources
        avg_reliability = 0.0
        if scored_sources:
            scores = [s.reliability_score or 1 for s in scored_sources]
            avg_reliability = sum(scores) / len(scores)
        has_primary = any(s.authority_level == "primary" for s in scored_sources)

        verified_data.append({
            "verdict": claim.verdict,
            "confidence": claim.confidence,
            "priority": claim.priority or 3,
            "category": claim.category or "general_fact",
            "source_count": len(scored_sources),
            "avg_source_reliability": avg_reliability,
            "has_absolutist_language": claim.has_absolutist_language or False,
            "has_primary_source": has_primary,
        })

    stats = scoring_svc.compute_trust_score(verified_data)

    return ResultsResponse(
        video_info=VideoInfo.model_validate(video),
        trust_score=video.trust_score,
        claims=claims_out,
        stats=stats,
        methodology_summary=video.methodology_summary,
    )


@router.get("/claims/{video_id}")
def get_claims(video_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return all claims for a video without full sources."""
    claims = db.query(Claim).filter(Claim.video_id == video_id).order_by(Claim.timestamp).all()
    if not claims:
        raise HTTPException(status_code=404, detail="No claims found for this video.")
    from app.schemas.claim_schema import ClaimSchema
    return [ClaimSchema.model_validate(c) for c in claims]


@router.get("/sources/{claim_id}")
def get_sources(claim_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return all sources for a specific claim."""
    from app.db.models import Source
    sources = db.query(Source).filter(Source.claim_id == claim_id).all()
    return [SourceSchema.model_validate(s) for s in sources]
