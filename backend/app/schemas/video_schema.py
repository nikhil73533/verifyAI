from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime
import uuid


class AnalyzeRequest(BaseModel):
    url: str


class AnalyzeResponse(BaseModel):
    job_id: uuid.UUID


class StatusResponse(BaseModel):
    job_id: uuid.UUID
    status: str  # PENDING | PROCESSING | COMPLETED | FAILED
    error_message: Optional[str] = None


class VideoInfo(BaseModel):
    id: uuid.UUID
    youtube_url: str
    title: Optional[str]
    channel: Optional[str]
    duration: Optional[float]
    trust_score: Optional[float]
    status: str
    total_claims_extracted: Optional[int] = None
    claims_after_triage: Optional[int] = None
    methodology_summary: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
