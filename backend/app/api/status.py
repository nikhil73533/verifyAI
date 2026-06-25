import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.db.models import Video

router = APIRouter()


class StatusResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class ProgressResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    progress_step: Optional[str] = None
    progress_pct: int = 0
    progress_detail: Optional[str] = None
    total_claims_extracted: Optional[int] = None
    claims_after_triage: Optional[int] = None
    trust_score: Optional[float] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


@router.get("/status/{job_id}", response_model=StatusResponse)
def get_status(job_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return the processing status of an analysis job."""
    video: Video = db.get(Video, job_id)
    if not video:
        raise HTTPException(status_code=404, detail="Job not found.")

    return StatusResponse(
        job_id=video.id,
        status=video.status,
        error_message=video.error_message,
    )


@router.get("/progress/{job_id}", response_model=ProgressResponse)
def get_progress(job_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return detailed progress of an analysis job for real-time UI updates."""
    video: Video = db.get(Video, job_id)
    if not video:
        raise HTTPException(status_code=404, detail="Job not found.")

    # Force a refresh to get latest from DB (background task may have updated)
    db.refresh(video)

    return ProgressResponse(
        job_id=video.id,
        status=video.status,
        progress_step=video.progress_step,
        progress_pct=video.progress_pct or 0,
        progress_detail=video.progress_detail,
        total_claims_extracted=video.total_claims_extracted,
        claims_after_triage=video.claims_after_triage,
        trust_score=video.trust_score,
        error_message=video.error_message,
    )
