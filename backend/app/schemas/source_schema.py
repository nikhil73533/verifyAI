from pydantic import BaseModel
from typing import Optional
import uuid
from datetime import datetime


class SourceSchema(BaseModel):
    id: uuid.UUID
    claim_id: uuid.UUID
    title: Optional[str]
    url: Optional[str]
    snippet: Optional[str]
    source_type: Optional[str]
    reliability_score: Optional[int] = None
    authority_level: Optional[str] = None
    is_relevant: Optional[bool] = True
    created_at: datetime

    class Config:
        from_attributes = True
