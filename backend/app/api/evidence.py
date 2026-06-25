"""
Evidence Upload API
Handle file uploads (images, videos, documents) as additional evidence sources.
"""

import os
import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import User, Evidence
from app.core.schemas.evidence import EvidenceSchema, EvidenceUploadResponse, get_file_type, ALLOWED_EXTENSIONS
from app.api.deps import get_current_user
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter()


@router.post("/upload", response_model=EvidenceUploadResponse)
async def upload_evidence(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Upload a file as evidence for claim verification.

    Supported formats:
    - Images: jpg, jpeg, png
    - Videos: mp4, avi, mov
    - Documents: txt, pdf, docx
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    # Validate extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' is not supported. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # Validate file size
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read()
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB",
        )

    # Determine file type
    file_type = get_file_type(ext)
    if not file_type:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    # Generate unique filename and save
    unique_filename = f"{uuid.uuid4()}{ext}"
    upload_dir = Path(settings.UPLOAD_DIR) / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / unique_filename

    try:
        with open(file_path, "wb") as f:
            f.write(content)
    except IOError as e:
        logger.error(f"Failed to save uploaded file: {e}")
        raise HTTPException(status_code=500, detail="Failed to save file")

    # Extract text content for documents
    extracted_text = None
    if file_type == "document":
        if ext == ".txt":
            try:
                extracted_text = content.decode("utf-8", errors="replace")
            except Exception:
                pass
        elif ext == ".pdf":
            try:
                from app.infrastructure.rag.pdf_extractor import PDFExtractor
                extractor = PDFExtractor()
                extracted_text = extractor.extract(str(file_path))
                logger.info(f"Extracted {len(extracted_text)} chars from PDF {file.filename}")
            except Exception as e:
                logger.warning(f"PDF extraction failed: {e}")
        elif ext in (".html", ".htm"):
            try:
                from app.infrastructure.rag.pdf_extractor import HTMLExtractor
                extractor = HTMLExtractor()
                extracted_text = extractor.extract(content.decode("utf-8", errors="replace"))
            except Exception as e:
                logger.warning(f"HTML extraction failed: {e}")
        elif ext in (".md", ".markdown"):
            try:
                from app.infrastructure.rag.pdf_extractor import MarkdownExtractor
                extractor = MarkdownExtractor()
                extracted_text = extractor.extract(content.decode("utf-8", errors="replace"))
            except Exception as e:
                logger.warning(f"Markdown extraction failed: {e}")

    # Persist evidence record
    evidence = Evidence(
        user_id=current_user.id,
        filename=unique_filename,
        original_filename=file.filename,
        file_type=file_type,
        mime_type=file.content_type,
        file_size_bytes=len(content),
        storage_path=str(file_path),
        extracted_text=extracted_text,
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)

    logger.info(f"Evidence uploaded: {file.filename} ({file_type}) by user {current_user.id}")

    return EvidenceUploadResponse(
        evidence_id=evidence.id,
        filename=file.filename,
        file_type=file_type,
    )


@router.get("/list", response_model=list[EvidenceSchema])
def list_evidence(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all evidence files uploaded by the current user."""
    evidence_files = (
        db.query(Evidence)
        .filter(Evidence.user_id == current_user.id)
        .order_by(Evidence.created_at.desc())
        .all()
    )
    return [EvidenceSchema.model_validate(e) for e in evidence_files]


@router.delete("/{evidence_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_evidence(
    evidence_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an evidence file."""
    evidence = (
        db.query(Evidence)
        .filter(Evidence.id == evidence_id, Evidence.user_id == current_user.id)
        .first()
    )
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")

    # Delete file from disk
    try:
        file_path = Path(evidence.storage_path)
        if file_path.exists():
            file_path.unlink()
    except Exception as e:
        logger.warning(f"Failed to delete file {evidence.storage_path}: {e}")

    db.delete(evidence)
    db.commit()
