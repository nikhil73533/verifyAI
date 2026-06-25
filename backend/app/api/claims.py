"""
Claims API
Extract and verify claims from text, PDFs, YouTube transcripts, and more.
Claims are extracted first; verification only runs on user-selected claims.
"""

import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import User, Video, Claim, Source
from app.api.deps import get_current_user
from app.services.claim_extractor import ClaimExtractorService
from app.services.search_service import SearchService
from app.services.source_quality_service import SourceQualityService
from app.services.verification_service import VerificationService
from app.infrastructure.memory.memory_manager import MemoryManager
from app.infrastructure.memory.working_memory import get_working_memory

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Schemas ──────────────────────────────────────────────────────────

class ExtractClaimsRequest(BaseModel):
    content: str = Field(..., description="Text content to extract claims from")
    source: str = Field(default="text", description="Source description e.g. 'pdf:doc.pdf'")
    session_id: Optional[str] = Field(None, description="Working memory session ID")


class ExtractedClaimResponse(BaseModel):
    id: str
    claim: str
    timestamp: Optional[float]
    source: str
    category: str
    confidence: float
    claim_type: str
    priority: int
    has_absolutist_language: bool
    check_approach: str
    status: str


class ExtractResponse(BaseModel):
    session_id: str
    claims: List[ExtractedClaimResponse]
    total: int
    source: str


class VerifyClaimsRequest(BaseModel):
    claim_ids: List[str] = Field(..., description="IDs of claims to verify")
    session_id: str = Field(..., description="Working memory session ID")
    use_rag_context: bool = Field(default=True, description="Use RAG context for verification")


class VerificationResultResponse(BaseModel):
    claim_id: str
    claim_text: str
    verdict: str
    confidence: float
    explanation: str
    reasoning: str
    methodology: str
    sources: List[dict]
    rag_context: Optional[List[dict]] = None
    suggested_correction: Optional[str] = None


class VerifyResponse(BaseModel):
    session_id: str
    results: List[VerificationResultResponse]
    total_verified: int


class ClaimSessionResponse(BaseModel):
    session_id: str
    claims: List[ExtractedClaimResponse]
    selected_ids: List[str]
    source: Optional[str]
    claim_count: int


# ─── Endpoints ────────────────────────────────────────────────────────

@router.post("/extract", response_model=ExtractResponse)
async def extract_claims(
    body: ExtractClaimsRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Extract claims from provided text content.
    Returns claims immediately — does NOT auto-verify.
    User must select claims and call /verify to run verification.
    """
    if not body.content or not body.content.strip():
        raise HTTPException(status_code=400, detail="Content cannot be empty")

    # Generate session ID if not provided
    session_id = body.session_id or str(uuid.uuid4())

    try:
        extractor = ClaimExtractorService()
        raw_claims = extractor.extract_from_text(body.content)

        # Add unique IDs and source to each claim
        enriched_claims = []
        for i, claim in enumerate(raw_claims):
            enriched = {
                "id": str(uuid.uuid4()),
                "claim": claim.get("claim", ""),
                "timestamp": claim.get("timestamp"),
                "source": body.source,
                "category": claim.get("category", "other"),
                "confidence": _priority_to_confidence(claim.get("priority", 3)),
                "claim_type": _detect_claim_type(claim),
                "priority": claim.get("priority", 3),
                "has_absolutist_language": claim.get("has_absolutist_language", False),
                "check_approach": claim.get("check_approach", ""),
                "status": "extracted",
            }
            enriched_claims.append(enriched)

        # Store in working memory
        memory = get_working_memory()
        memory.set_extracted_claims(session_id, enriched_claims)
        memory.set_analysis_job(session_id, None, body.source)

        logger.info(
            f"Extracted {len(enriched_claims)} claims for user {current_user.id} "
            f"session {session_id[:8]}"
        )

        return ExtractResponse(
            session_id=session_id,
            claims=[ExtractedClaimResponse(**c) for c in enriched_claims],
            total=len(enriched_claims),
            source=body.source,
        )

    except Exception as e:
        logger.error(f"Claim extraction failed: {e}")
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@router.post("/verify", response_model=VerifyResponse)
async def verify_claims(
    body: VerifyClaimsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Verify ONLY the user-selected claims.
    Never auto-verifies all claims.

    For each selected claim:
    Claim → Evidence Retrieval → Source Ranking → Verification → Verdict
    """
    if not body.claim_ids:
        raise HTTPException(status_code=400, detail="No claim IDs provided")

    memory = get_working_memory()
    all_claims = memory.get_extracted_claims(body.session_id)

    if not all_claims:
        raise HTTPException(
            status_code=404,
            detail=f"No claims found for session {body.session_id}. "
                   "Please extract claims first via POST /claims/extract"
        )

    # Filter to selected claim IDs only
    selected_claims = [c for c in all_claims if c.get("id") in body.claim_ids]
    if not selected_claims:
        raise HTTPException(
            status_code=400,
            detail="None of the provided claim IDs match extracted claims in this session"
        )

    # Initialize services
    search_svc = SearchService()
    quality_svc = SourceQualityService()
    verify_svc = VerificationService()
    memory_manager = MemoryManager()

    results = []

    for claim_data in selected_claims:
        claim_text = claim_data["claim"]
        category = claim_data.get("category", "general_fact")

        try:
            # Retrieve RAG context if enabled
            rag_context = []
            if body.use_rag_context:
                try:
                    context_data = memory_manager.retrieve_context_for_claim(
                        claim_text, body.session_id, db=db, semantic_top_k=3
                    )
                    rag_context = context_data.get("semantic_chunks", [])
                except Exception as e:
                    logger.warning(f"RAG context retrieval failed: {e}")

            # Evidence Retrieval
            sources = search_svc.search_evidence(claim_text, category=category)

            # Source Ranking
            scored_sources = quality_svc.score_sources(sources)
            quality_check = quality_svc.check_one_or_two_rule(scored_sources)

            # Verification
            result = verify_svc.verify_claim(
                claim_text,
                scored_sources,
                category=category,
                source_quality_check=quality_check,
            )

            # Peer review for high-priority or low-confidence claims
            if claim_data.get("priority", 3) >= 4 or result.get("confidence", 0) < 70:
                try:
                    review = verify_svc.peer_review(claim_text, result, scored_sources)
                    result["verdict"] = review["adjusted_verdict"]
                    result["confidence"] = review["adjusted_confidence"]
                    result["methodology"] = (
                        result.get("methodology", "") + "\n[Peer reviewed]"
                    ).strip()
                except Exception as e:
                    logger.warning(f"Peer review failed: {e}")

            results.append(VerificationResultResponse(
                claim_id=claim_data["id"],
                claim_text=claim_text,
                verdict=result.get("verdict", "Unverifiable"),
                confidence=result.get("confidence", 0.0),
                explanation=result.get("reason", ""),
                reasoning=result.get("reason", ""),
                methodology=result.get("methodology", ""),
                sources=[
                    {
                        "title": s.get("title"),
                        "url": s.get("url"),
                        "snippet": s.get("snippet", "")[:300],
                        "source_type": s.get("source_type"),
                        "reliability_score": s.get("reliability_score"),
                        "authority_level": s.get("authority_level"),
                    }
                    for s in scored_sources[:5]
                ],
                rag_context=[
                    {"text": c.get("text", "")[:400], "filename": c.get("filename"), "score": c.get("score")}
                    for c in rag_context[:3]
                ] if rag_context else None,
                suggested_correction=result.get("suggested_correction"),
            ))

            # Update claim status in working memory
            claim_data["status"] = "verified"

        except Exception as e:
            logger.error(f"Failed to verify claim '{claim_text[:60]}': {e}")
            results.append(VerificationResultResponse(
                claim_id=claim_data["id"],
                claim_text=claim_text,
                verdict="Unverifiable",
                confidence=0.0,
                explanation=f"Verification failed: {str(e)}",
                reasoning="",
                methodology="",
                sources=[],
            ))

    # Update memory with verified status
    memory.set_extracted_claims(body.session_id, all_claims)

    return VerifyResponse(
        session_id=body.session_id,
        results=results,
        total_verified=len(results),
    )


@router.get("/session/{session_id}", response_model=ClaimSessionResponse)
async def get_session_claims(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    """
    Get all extracted claims for a working memory session.
    Used to restore the claims panel on page reload.
    """
    memory = get_working_memory()
    claims = memory.get_extracted_claims(session_id)
    selected = memory.get_selected_claims(session_id)
    summary = memory.get_session_summary(session_id)

    return ClaimSessionResponse(
        session_id=session_id,
        claims=[ExtractedClaimResponse(**c) for c in claims],
        selected_ids=[c.get("id") for c in selected],
        source=summary.get("source_description"),
        claim_count=len(claims),
    )


@router.post("/session/{session_id}/select")
async def select_claims(
    session_id: str,
    claim_ids: List[str],
    current_user: User = Depends(get_current_user),
):
    """Mark claims as selected for verification."""
    memory = get_working_memory()
    memory.select_claims(session_id, claim_ids)
    return {"session_id": session_id, "selected_count": len(claim_ids)}


@router.delete("/session/{session_id}")
async def clear_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    """Clear a working memory session."""
    memory = get_working_memory()
    memory.clear(session_id)
    return {"message": "Session cleared", "session_id": session_id}


# ─── Helpers ──────────────────────────────────────────────────────────

def _priority_to_confidence(priority: int) -> float:
    """Convert priority (1-5) to confidence score (0.0-1.0)."""
    # Priority 5 = highest = 0.95 confidence, Priority 1 = lowest = 0.40
    mapping = {5: 0.95, 4: 0.80, 3: 0.65, 2: 0.50, 1: 0.40}
    return mapping.get(priority, 0.60)


def _detect_claim_type(claim: dict) -> str:
    """Detect whether a claim is verifiable, assertion, or statement."""
    claim_text = claim.get("claim", "").lower()
    priority = claim.get("priority", 3)

    # High priority with absolutist language → verifiable
    if claim.get("has_absolutist_language") or priority >= 4:
        return "verifiable"

    # Contains specific statistics, dates, names → verifiable
    import re
    if re.search(r"\d+%|\d{4}|\d+\s+(?:million|billion|thousand)", claim_text):
        return "verifiable"

    # Opinion indicators → assertion
    opinion_words = ["believe", "think", "feel", "seem", "appear", "claim", "argue", "suggest"]
    if any(w in claim_text for w in opinion_words):
        return "assertion"

    # Default
    return "statement"
