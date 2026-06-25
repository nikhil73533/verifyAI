"""
Chat Schemas
Pydantic v2 models for conversations, messages, and chat interactions.
"""

import uuid
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field


# ─── Message Schemas ───────────────────────────────────────────────────
class MessageCreate(BaseModel):
    """Schema for sending a new chat message."""
    content: str = Field(min_length=1, max_length=10000)
    conversation_id: Optional[uuid.UUID] = None  # None = create new conversation


class MessageSchema(BaseModel):
    """Schema for a chat message in responses."""
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str  # user, assistant, system
    content: str
    metadata_json: Optional[Any] = None
    video_id: Optional[uuid.UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Conversation Schemas ──────────────────────────────────────────────
class ConversationCreate(BaseModel):
    """Schema for creating a new conversation."""
    title: Optional[str] = Field("New Conversation", max_length=255)


class ConversationUpdate(BaseModel):
    """Schema for updating a conversation (rename, archive)."""
    title: Optional[str] = Field(None, max_length=255)
    status: Optional[str] = None  # active, archived


class ConversationSchema(BaseModel):
    """Schema for a conversation in responses."""
    id: uuid.UUID
    user_id: uuid.UUID
    title: Optional[str] = "New Conversation"
    status: str = "active"
    created_at: datetime
    updated_at: Optional[datetime] = None
    message_count: int = 0
    last_message_preview: Optional[str] = None

    class Config:
        from_attributes = True


class ConversationDetail(ConversationSchema):
    """Schema for a conversation with all messages."""
    messages: List[MessageSchema] = []


# ─── Chat Response ─────────────────────────────────────────────────────
class ChatResponse(BaseModel):
    """Schema for the response to a chat message."""
    conversation_id: uuid.UUID
    user_message: MessageSchema
    assistant_message: MessageSchema
    # If the message triggered analysis, include job info
    analysis_job_id: Optional[uuid.UUID] = None
    request_type: str = "normal_query"  # Maps to RequestType enum
