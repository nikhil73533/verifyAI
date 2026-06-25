from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid


class ClaimSchema(BaseModel):
    id: uuid.UUID
    video_id: uuid.UUID
    timestamp: Optional[float]
    claim_text: str
    category: Optional[str]
    priority: Optional[int]
    has_absolutist_language: Optional[bool] = False
    check_approach: Optional[str]
    verdict: Optional[str]
    confidence: Optional[float]
    explanation: Optional[str]
    methodology: Optional[str]
    source_quality_summary: Optional[str]
    language_flags: Optional[List[str]] = None
    suggested_correction: Optional[str]
    review_verdict: Optional[str]
    review_confidence: Optional[float]
    review_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ClaimWithSources(ClaimSchema):
    sources: List["SourceSchema"] = []


class ResultsResponse(BaseModel):
    video_info: "VideoInfo"
    trust_score: Optional[float]
    claims: List[ClaimWithSources]
    stats: "ScoreStats"
    methodology_summary: Optional[str] = None


from app.schemas.source_schema import SourceSchema  # noqa: E402
from app.schemas.video_schema import VideoInfo  # noqa: E402
from app.schemas.scoring_schema import ScoreStats  # noqa: E402

ClaimWithSources.model_rebuild()
ResultsResponse.model_rebuild()
