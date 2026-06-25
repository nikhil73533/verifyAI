"""
Evidence Schemas
Pydantic v2 models for file upload evidence.
"""

import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class EvidenceSchema(BaseModel):
    """Schema for evidence file metadata in responses."""
    id: uuid.UUID
    message_id: Optional[uuid.UUID] = None
    user_id: uuid.UUID
    filename: str
    original_filename: str
    file_type: str  # image, video, document
    mime_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    extracted_text: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class EvidenceUploadResponse(BaseModel):
    """Schema for the response after uploading evidence."""
    evidence_id: uuid.UUID
    filename: str
    file_type: str
    message: str = "File uploaded successfully"


# Allowed file extensions
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov"}
ALLOWED_DOCUMENT_EXTENSIONS = {".txt", ".pdf", ".docx"}
ALLOWED_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS | ALLOWED_DOCUMENT_EXTENSIONS


def get_file_type(extension: str) -> Optional[str]:
    """Determine file type from extension."""
    ext = extension.lower()
    if ext in ALLOWED_IMAGE_EXTENSIONS:
        return "image"
    if ext in ALLOWED_VIDEO_EXTENSIONS:
        return "video"
    if ext in ALLOWED_DOCUMENT_EXTENSIONS:
        return "document"
    return None
