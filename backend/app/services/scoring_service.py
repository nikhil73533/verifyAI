"""
Scoring Service
Computes the overall trust score using a multi-factor weighted methodology:
  - Verdict weight (how truthful the claim is)
  - Confidence weight (how sure the verifier is)
  - Source quality weight (reliability of evidence)
  - Source count bonus (more diverse sources = more trustworthy)
  - Priority weight (higher-impact claims count more)
"""

import logging
from typing import List, Dict, Any
from collections import Counter
from app.schemas.scoring_schema import ScoreStats

logger = logging.getLogger(__name__)

# Verdict base scores (0 = completely untrustworthy, 1 = fully trustworthy)
VERDICT_WEIGHTS: Dict[str, float] = {
    "True": 1.0,
    "Partially True": 0.6,
    "Misleading": 0.2,
    "False": 0.0,
    "Unverifiable": 0.4,  # Slightly penalize — can't verify means can't trust
}

# Priority multipliers — high-impact claims matter more
PRIORITY_MULTIPLIER: Dict[int, float] = {
    5: 2.0,   # Critical claims
    4: 1.5,   # High priority
    3: 1.0,   # Normal
    2: 0.8,   # Low priority
    1: 0.6,   # Trivial
}


class ScoringService:
    def compute_trust_score(
        self,
        claims: List[Dict[str, Any]],
    ) -> ScoreStats:
        """
        Compute the overall trust score using multi-factor weighting.

        Scoring Formula:
        For each claim:
          base_score = verdict_weight × (confidence / 100)
          source_bonus = min(0.15, source_reliability_avg / 5 × 0.15)
          source_count_bonus = min(0.1, source_count / 5 × 0.1)
          claim_score = base_score + source_bonus + source_count_bonus
          claim_weight = priority_multiplier × (0.5 + 0.5 × confidence/100)

        trust_score = weighted_sum(claim_scores) / sum(weights) × 100

        Args:
            claims: List of verified claim dicts with keys:
                - verdict, confidence, priority, source_count,
                - avg_source_reliability, has_absolutist_language, category

        Returns:
            ScoreStats object with comprehensive metrics.
        """
        if not claims:
            return ScoreStats(
                trust_score=0.0,
                total_claims=0,
                true_claims=0,
                false_claims=0,
                partially_true_claims=0,
                misleading_claims=0,
                unverifiable_claims=0,
            )

        counts = Counter()
        weighted_sum = 0.0
        weight_total = 0.0
        total_reliability = 0.0
        total_source_count = 0
        primary_source_claims = 0
        absolutist_count = 0
        high_priority_count = 0
        category_counts = Counter()

        for claim in claims:
            verdict = claim.get("verdict", "Unverifiable")
            if verdict not in VERDICT_WEIGHTS:
                verdict = "Unverifiable"
            counts[verdict] += 1

            confidence = float(claim.get("confidence", 50)) / 100.0  # 0-1 scale
            priority = int(claim.get("priority", 3))
            source_count = int(claim.get("source_count", 0))
            avg_reliability = float(claim.get("avg_source_reliability", 0))
            has_absolutist = bool(claim.get("has_absolutist_language", False))
            category = claim.get("category", "general_fact")
            has_primary = bool(claim.get("has_primary_source", False))

            # Track metrics
            total_reliability += avg_reliability
            total_source_count += source_count
            if has_primary:
                primary_source_claims += 1
            if has_absolutist:
                absolutist_count += 1
            if priority >= 4:
                high_priority_count += 1
            category_counts[category] += 1

            # ── Score Calculation ──
            # Base: verdict × confidence
            verdict_weight = VERDICT_WEIGHTS.get(verdict, 0.4)
            base_score = verdict_weight * confidence

            # Source quality bonus (up to +0.15)
            source_quality_bonus = min(0.15, (avg_reliability / 5.0) * 0.15) if avg_reliability > 0 else 0

            # Source diversity bonus (up to +0.1 for having 5+ sources)
            source_count_bonus = min(0.1, (source_count / 5.0) * 0.1) if source_count > 0 else 0

            # Absolutist language penalty
            absolutist_penalty = 0.05 if has_absolutist and verdict in ("True", "Partially True") else 0

            claim_score = base_score + source_quality_bonus + source_count_bonus - absolutist_penalty
            claim_score = max(0.0, min(1.0, claim_score))  # Clamp to [0, 1]

            # Weight this claim by priority and confidence
            priority_mult = PRIORITY_MULTIPLIER.get(priority, 1.0)
            claim_weight = priority_mult * (0.5 + 0.5 * confidence)

            weighted_sum += claim_score * claim_weight
            weight_total += claim_weight

        trust_score = round((weighted_sum / weight_total) * 100, 1) if weight_total > 0 else 0.0
        n = len(claims)

        avg_source_reliability = round(total_reliability / n, 2) if n > 0 else 0.0
        avg_source_count = round(total_source_count / n, 1) if n > 0 else 0.0

        logger.info(
            f"Trust score: {trust_score} | "
            f"True={counts['True']} False={counts['False']} "
            f"Partial={counts['Partially True']} Misleading={counts['Misleading']} "
            f"Unverifiable={counts['Unverifiable']} | "
            f"Avg reliability: {avg_source_reliability} | "
            f"Avg sources/claim: {avg_source_count}"
        )

        return ScoreStats(
            trust_score=trust_score,
            total_claims=n,
            true_claims=counts["True"],
            false_claims=counts["False"],
            partially_true_claims=counts["Partially True"],
            misleading_claims=counts["Misleading"],
            unverifiable_claims=counts["Unverifiable"],
            avg_source_reliability=avg_source_reliability,
            avg_source_count=avg_source_count,
            claims_with_primary_sources=primary_source_claims,
            claims_with_absolutist_language=absolutist_count,
            high_priority_claims=high_priority_count,
            category_breakdown=dict(category_counts),
        )
