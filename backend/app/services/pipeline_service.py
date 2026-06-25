"""
Pipeline Service
Orchestrates the complete 4-phase fact-checking pipeline with real-time progress tracking:

  Phase 1: Claim Identification & Triage (0% → 25%)
    - Fetch transcript → Chunk → Extract claims → Categorize → Prioritize → Filter

  Phase 2: Information Gathering & Verification (25% → 75%)
    - Category-aware multi-source search (Triad) → Source quality scoring → 1-or-2 Rule → Verify

  Phase 3: Contextualization & Review (75% → 90%)
    - Peer review (Two-Layer Principle) → Language audit → Verdict adjudication

  Phase 4: Scoring & Reporting (90% → 100%)
    - Multi-factor scoring → Methodology summary → Persist results
"""

import logging
import uuid
from sqlalchemy.orm import Session
from app.db.models import Video, Claim, Source
from app.services.transcript_service import TranscriptService
from app.services.chunk_service import ChunkService
from app.services.claim_extractor import ClaimExtractorService
from app.services.search_service import SearchService
from app.services.source_quality_service import SourceQualityService
from app.services.verification_service import VerificationService
from app.services.scoring_service import ScoringService

logger = logging.getLogger(__name__)


def _update_progress(video: Video, db: Session, step: str, pct: int, detail: str):
    """Update progress tracking fields on the video and commit."""
    video.progress_step = step
    video.progress_pct = pct
    video.progress_detail = detail
    db.commit()
    logger.info(f"[{video.id}] Progress: {pct}% — {step}: {detail}")


def run_pipeline(video_id: uuid.UUID, db: Session) -> None:
    """
    Full 4-phase fact-checking pipeline run as a background task.
    """
    video: Video = db.get(Video, video_id)
    if not video:
        logger.error(f"Video {video_id} not found in DB — aborting pipeline")
        return

    def _mark_failed(msg: str):
        video.status = "FAILED"
        video.error_message = msg
        video.progress_step = "failed"
        video.progress_pct = 0
        video.progress_detail = msg
        db.commit()

    try:
        # ══════════════════════════════════════════════════════════════════
        # PHASE 1: CLAIM IDENTIFICATION & TRIAGE (0% → 25%)
        # ══════════════════════════════════════════════════════════════════
        video.status = "PROCESSING"
        _update_progress(video, db, "fetching_transcript", 2, "Connecting to YouTube and fetching transcript...")

        # ── Step 1.1: Fetch Transcript ─────────────────────────────────
        transcript_svc = TranscriptService()
        transcript = transcript_svc.get_transcript(video.youtube_url)
        _update_progress(video, db, "chunking", 8, f"Transcript fetched — {len(transcript)} segments. Chunking...")

        # ── Step 1.2: Chunking ─────────────────────────────────────────
        chunk_svc = ChunkService()
        chunks = chunk_svc.chunk_transcript(transcript)
        _update_progress(video, db, "extracting_claims", 12, f"Created {len(chunks)} chunks. Extracting claims with AI...")

        # ── Step 1.3: Extract, Categorize & Triage Claims ──────────────
        extractor = ClaimExtractorService()
        raw_claims = extractor.extract_from_chunks(chunks)

        if not raw_claims:
            _update_progress(video, db, "completed", 100, "No factual claims found in this video.")
            video.total_claims_extracted = 0
            video.claims_after_triage = 0
            video.trust_score = None
            video.methodology_summary = "No factual claims could be extracted from this video's transcript."
            video.status = "COMPLETED"
            db.commit()
            return

        video.total_claims_extracted = len(raw_claims)
        video.claims_after_triage = len(raw_claims)
        _update_progress(video, db, "claims_extracted", 25,
                         f"Extracted {len(raw_claims)} claims across {len(set(c.get('category', '?') for c in raw_claims))} categories")

        # ══════════════════════════════════════════════════════════════════
        # PHASE 2: INFORMATION GATHERING & VERIFICATION (25% → 75%)
        # ══════════════════════════════════════════════════════════════════
        search_svc = SearchService()
        quality_svc = SourceQualityService()
        verify_svc = VerificationService()

        verified_claims = []
        claim_rows: list[Claim] = []
        total_claims = len(raw_claims)

        for i, raw in enumerate(raw_claims):
            claim_text = raw["claim"]
            category = raw.get("category", "general_fact")
            timestamp = raw.get("timestamp", 0.0)
            priority = raw.get("priority", 3)

            # Calculate progress: 25% + (i/total * 50%) for the verification phase
            claim_pct = 25 + int((i / total_claims) * 50)
            _update_progress(video, db, "verifying_claims", claim_pct,
                             f"Verifying claim {i+1}/{total_claims}: {claim_text[:80]}...")

            try:
                # ── Step 2.1: Category-Aware Multi-Source Search ────────────
                sources = search_svc.search_evidence(claim_text, category=category)

                # ── Step 2.2: Score Source Quality ──────────────────────────
                scored_sources = quality_svc.score_sources(sources)

                # ── Step 2.3: Check 1-or-2 Rule ────────────────────────────
                quality_check = quality_svc.check_one_or_two_rule(scored_sources)
                avg_reliability = quality_svc.get_avg_reliability(scored_sources)

                # ── Step 2.4: Verify Claim ─────────────────────────────────
                result = verify_svc.verify_claim(
                    claim_text,
                    scored_sources,
                    category=category,
                    source_quality_check=quality_check,
                )

                # ══════════════════════════════════════════════════════════════
                # PHASE 3: CONTEXTUALIZATION & REVIEW (integrated per-claim)
                # ══════════════════════════════════════════════════════════════
                review_result = None
                if priority >= 4 or result.get("confidence", 0) < 70:
                    _update_progress(video, db, "peer_reviewing", claim_pct,
                                     f"Peer reviewing claim {i+1}/{total_claims}...")
                    review_result = verify_svc.peer_review(claim_text, result, scored_sources)

                # Determine final verdict
                final_verdict = result["verdict"]
                final_confidence = result["confidence"]
                review_notes = None

                if review_result:
                    final_verdict = review_result["adjusted_verdict"]
                    final_confidence = review_result["adjusted_confidence"]
                    review_notes = review_result.get("review_notes", "")

                # ── Persist Claim ──────────────────────────────────────────
                claim_row = Claim(
                    video_id=video.id,
                    timestamp=timestamp,
                    claim_text=claim_text,
                    category=category,
                    priority=priority,
                    has_absolutist_language=raw.get("has_absolutist_language", False),
                    check_approach=raw.get("check_approach", ""),
                    verdict=final_verdict,
                    confidence=final_confidence,
                    explanation=result.get("reason", ""),
                    methodology=result.get("methodology", ""),
                    source_quality_summary=result.get("source_quality_summary", ""),
                    language_flags=result.get("language_flags", []),
                    suggested_correction=result.get("suggested_correction"),
                    review_verdict=review_result.get("adjusted_verdict") if review_result else None,
                    review_confidence=review_result.get("adjusted_confidence") if review_result else None,
                    review_notes=review_notes,
                )
                db.add(claim_row)
                db.flush()

                # Persist scored sources
                for src in scored_sources:
                    src_row = Source(
                        claim_id=claim_row.id,
                        title=src.get("title"),
                        url=src.get("url"),
                        snippet=src.get("snippet"),
                        source_type=src.get("source_type"),
                        reliability_score=src.get("reliability_score"),
                        authority_level=src.get("authority_level"),
                        is_relevant=src.get("is_relevant", True),
                    )
                    db.add(src_row)

                # Track for scoring
                has_primary = any(s.get("authority_level") == "primary" for s in scored_sources)
                verified_claims.append({
                    "verdict": final_verdict,
                    "confidence": final_confidence,
                    "priority": priority,
                    "category": category,
                    "source_count": len(scored_sources),
                    "avg_source_reliability": avg_reliability,
                    "has_absolutist_language": raw.get("has_absolutist_language", False),
                    "has_primary_source": has_primary,
                })
                claim_rows.append(claim_row)

            except Exception as e:
                logger.error(f"[{video_id}] Failed to verify claim {i+1}: {e}")
                claim_row = Claim(
                    video_id=video.id,
                    timestamp=timestamp,
                    claim_text=claim_text,
                    category=category,
                    priority=priority,
                    verdict="Unverifiable",
                    confidence=0.0,
                    explanation=f"Verification failed: {str(e)}",
                )
                db.add(claim_row)
                verified_claims.append({
                    "verdict": "Unverifiable",
                    "confidence": 0.0,
                    "priority": priority,
                    "category": category,
                    "source_count": 0,
                    "avg_source_reliability": 0.0,
                    "has_absolutist_language": False,
                    "has_primary_source": False,
                })
                continue

        # ══════════════════════════════════════════════════════════════════
        # PHASE 4: SCORING & REPORTING (90% → 100%)
        # ══════════════════════════════════════════════════════════════════
        _update_progress(video, db, "scoring", 90, "Computing trust score and generating report...")

        scoring_svc = ScoringService()
        stats = scoring_svc.compute_trust_score(verified_claims)

        methodology_summary = (
            f"Analyzed {len(raw_claims)} claims extracted from video transcript. "
            f"Claims were categorized by type and prioritized by public impact. "
            f"Evidence was gathered from {stats.claims_with_primary_sources} primary sources, "
            f"academic databases, encyclopedias, news articles, and web search. "
            f"Average source reliability: {stats.avg_source_reliability}/5. "
            f"Average sources per claim: {stats.avg_source_count}. "
            f"High-priority claims ({stats.high_priority_claims}) received independent peer review. "
            f"Claims with absolutist language ({stats.claims_with_absolutist_language}) were flagged for precision."
        )

        video.trust_score = stats.trust_score
        video.methodology_summary = methodology_summary
        video.status = "COMPLETED"
        _update_progress(video, db, "completed", 100,
                         f"Analysis complete — Trust Score: {stats.trust_score}/100 — {len(raw_claims)} claims verified")

        logger.info(f"[{video_id}] Pipeline complete — trust score: {stats.trust_score}")

    except ValueError as e:
        logger.warning(f"[{video_id}] Pipeline value error: {e}")
        _mark_failed(str(e))
    except Exception as e:
        logger.exception(f"[{video_id}] Unexpected pipeline error: {e}")
        _mark_failed(f"Internal error: {str(e)}")
