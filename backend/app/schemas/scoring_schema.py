from pydantic import BaseModel
from typing import Dict


class ScoreStats(BaseModel):
    trust_score: float
    total_claims: int
    true_claims: int
    false_claims: int
    partially_true_claims: int
    misleading_claims: int
    unverifiable_claims: int
    # Enhanced scoring metrics
    avg_source_reliability: float = 0.0
    avg_source_count: float = 0.0
    claims_with_primary_sources: int = 0
    claims_with_absolutist_language: int = 0
    high_priority_claims: int = 0
    category_breakdown: Dict[str, int] = {}
