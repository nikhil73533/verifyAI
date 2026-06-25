"""
Database Models — Extended
Adds User, Conversation, Message, and Evidence models
while keeping the existing Video, Claim, and Source models.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, ForeignKey, Text, DateTime, Boolean, Integer, JSON, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.database import Base


# ═══════════════════════════════════════════════════════════════════════
# USER MODEL
# ═══════════════════════════════════════════════════════════════════════
class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(Text, nullable=False)
    display_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")


# ═══════════════════════════════════════════════════════════════════════
# CONVERSATION MODEL
# ═══════════════════════════════════════════════════════════════════════
class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=True, default="New Conversation")
    status = Column(String(20), nullable=False, default="active")  # active, archived, deleted
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan",
                            order_by="Message.created_at")


# ═══════════════════════════════════════════════════════════════════════
# MESSAGE MODEL
# ═══════════════════════════════════════════════════════════════════════
class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    # Structured data attached to assistant messages (claim results, analysis data, etc.)
    metadata_json = Column(JSON, nullable=True)
    # If this message triggered a pipeline run, link to it
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    conversation = relationship("Conversation", back_populates="messages")
    video = relationship("Video", foreign_keys=[video_id])
    evidence_files = relationship("Evidence", back_populates="message", cascade="all, delete-orphan")


# ═══════════════════════════════════════════════════════════════════════
# EVIDENCE MODEL (uploaded files)
# ═══════════════════════════════════════════════════════════════════════
class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # image, video, document
    mime_type = Column(String(100), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    storage_path = Column(Text, nullable=False)  # Local path to uploaded file
    # Extracted text content (OCR for images, transcription for videos, text for documents)
    extracted_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    message = relationship("Message", back_populates="evidence_files")
    user = relationship("User")


# ═══════════════════════════════════════════════════════════════════════
# EXISTING MODELS (kept for backward compatibility)
# ═══════════════════════════════════════════════════════════════════════
class Video(Base):
    __tablename__ = "videos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    youtube_url = Column(Text, nullable=False)
    title = Column(Text, nullable=True)
    channel = Column(Text, nullable=True)
    duration = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="PENDING")
    trust_score = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    total_claims_extracted = Column(Integer, nullable=True)
    claims_after_triage = Column(Integer, nullable=True)
    methodology_summary = Column(Text, nullable=True)
    # Progress tracking for real-time UI updates
    progress_step = Column(String(50), nullable=True, default="pending")
    progress_pct = Column(Integer, nullable=True, default=0)
    progress_detail = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    claims = relationship("Claim", back_populates="video", cascade="all, delete-orphan")


class Claim(Base):
    __tablename__ = "claims"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id", ondelete="CASCADE"), nullable=False)
    timestamp = Column(Float, nullable=True)  # seconds
    claim_text = Column(Text, nullable=False)
    category = Column(String(50), nullable=True)  # expanded category set (25+ categories)
    priority = Column(Integer, nullable=True)  # 1-5 scale
    has_absolutist_language = Column(Boolean, default=False)
    check_approach = Column(Text, nullable=True)  # how to verify this claim
    verdict = Column(String(20), nullable=True)
    confidence = Column(Float, nullable=True)
    explanation = Column(Text, nullable=True)
    methodology = Column(Text, nullable=True)  # verification methodology used
    source_quality_summary = Column(Text, nullable=True)
    language_flags = Column(JSON, nullable=True)  # list of flagged language issues
    suggested_correction = Column(Text, nullable=True)  # more precise version of claim
    review_verdict = Column(String(20), nullable=True)  # peer review verdict
    review_confidence = Column(Float, nullable=True)
    review_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    video = relationship("Video", back_populates="claims")
    sources = relationship("Source", back_populates="claim", cascade="all, delete-orphan")


class Source(Base):
    __tablename__ = "sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    title = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    snippet = Column(Text, nullable=True)
    source_type = Column(String(30), nullable=True)  # wikipedia, pubmed, web, semantic_scholar, news, government
    reliability_score = Column(Integer, nullable=True)  # 1-5 scale
    authority_level = Column(String(20), nullable=True)  # primary, expert, secondary
    is_relevant = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="sources")
