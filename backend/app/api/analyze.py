from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import Video
from app.schemas.video_schema import AnalyzeRequest, AnalyzeResponse
from app.services.pipeline_service import run_pipeline
from app.services.transcript_service import TranscriptService
import re

router = APIRouter()

YT_PATTERN = re.compile(r"(?:v=|youtu\.be/|embed/|shorts/)([a-zA-Z0-9_-]{11})")


def _is_valid_youtube_url(url: str) -> bool:
    return bool(YT_PATTERN.search(url))



@router.post("/analyze", response_model=AnalyzeResponse)
async def start_analysis(
    body: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Accept a YouTube URL, create a video record, and kick off the
    background fact-checking pipeline.
    """
    if not _is_valid_youtube_url(body.url):
        raise HTTPException(status_code=422, detail="Invalid YouTube URL.")

    # Persist video record immediately so status can be polled
    video = Video(youtube_url=body.url, status="PENDING")
    db.add(video)
    db.commit()
    db.refresh(video)

    # Schedule background work — db session is injected via closure
    def _task():
        from app.db.database import SessionLocal
        task_db = SessionLocal()
        try:
            run_pipeline(video.id, task_db)
        finally:
            task_db.close()

    background_tasks.add_task(_task)

    return AnalyzeResponse(job_id=video.id)
