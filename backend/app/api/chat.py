"""
Chat API
Send messages, manage conversations, and interact with the fact-checking system.
"""

import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.database import get_db, SessionLocal
from app.db.models import User, Conversation, Message
from app.core.schemas.chat import (
    MessageCreate, MessageSchema,
    ConversationSchema, ConversationUpdate, ConversationDetail,
    ChatResponse,
)
from app.api.deps import get_current_user
from app.orchestration.chat_orchestrator import ChatOrchestrator
from app.services.pipeline_service import run_pipeline

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Chat Send ─────────────────────────────────────────────────────────
@router.post("/send", response_model=ChatResponse)
def send_message(
    body: MessageCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Send a chat message and receive a response.
    Automatically classifies the request type and routes accordingly.
    """
    orchestrator = ChatOrchestrator()

    result = orchestrator.process_message(
        user_id=current_user.id,
        content=body.content,
        conversation_id=body.conversation_id,
        db=db,
    )

    # If YouTube analysis was triggered, start background pipeline
    if result.get("analysis_job_id"):
        video_id = result["analysis_job_id"]

        def _run_pipeline():
            task_db = SessionLocal()
            try:
                run_pipeline(video_id, task_db)
            finally:
                task_db.close()

        background_tasks.add_task(_run_pipeline)

    return ChatResponse(
        conversation_id=result["conversation_id"],
        user_message=MessageSchema.model_validate(result["user_message"]),
        assistant_message=MessageSchema.model_validate(result["assistant_message"]),
        analysis_job_id=result.get("analysis_job_id"),
        request_type=result["request_type"],
    )


# ─── Conversations CRUD ───────────────────────────────────────────────
@router.get("/conversations", response_model=List[ConversationSchema])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """List all conversations for the current user (newest first)."""
    conversations = (
        db.query(Conversation)
        .filter(
            Conversation.user_id == current_user.id,
            Conversation.status != "deleted",
        )
        .order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = []
    for conv in conversations:
        # Get message count and last message preview
        msg_count = db.query(func.count(Message.id)).filter(Message.conversation_id == conv.id).scalar()
        last_msg = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .first()
        )

        result.append(ConversationSchema(
            id=conv.id,
            user_id=conv.user_id,
            title=conv.title,
            status=conv.status,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=msg_count or 0,
            last_message_preview=last_msg.content[:100] if last_msg else None,
        ))

    return result


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a conversation with all its messages."""
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.created_at)
        .all()
    )
    msg_count = len(messages)
    last_msg = messages[-1] if messages else None

    return ConversationDetail(
        id=conv.id,
        user_id=conv.user_id,
        title=conv.title,
        status=conv.status,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=msg_count,
        last_message_preview=last_msg.content[:100] if last_msg else None,
        messages=[MessageSchema.model_validate(m) for m in messages],
    )


@router.patch("/conversations/{conversation_id}", response_model=ConversationSchema)
def update_conversation(
    conversation_id: uuid.UUID,
    body: ConversationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a conversation (rename, archive)."""
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if body.title is not None:
        conv.title = body.title
    if body.status is not None:
        conv.status = body.status

    db.commit()
    db.refresh(conv)

    msg_count = db.query(func.count(Message.id)).filter(Message.conversation_id == conv.id).scalar()

    return ConversationSchema(
        id=conv.id,
        user_id=conv.user_id,
        title=conv.title,
        status=conv.status,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=msg_count or 0,
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Soft-delete a conversation."""
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv.status = "deleted"
    db.commit()


@router.get("/conversations/search", response_model=List[ConversationSchema])
def search_conversations(
    q: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search conversations by title or message content."""
    conversations = (
        db.query(Conversation)
        .filter(
            Conversation.user_id == current_user.id,
            Conversation.status != "deleted",
            Conversation.title.ilike(f"%{q}%"),
        )
        .order_by(Conversation.updated_at.desc())
        .limit(20)
        .all()
    )

    result = []
    for conv in conversations:
        msg_count = db.query(func.count(Message.id)).filter(Message.conversation_id == conv.id).scalar()
        result.append(ConversationSchema(
            id=conv.id,
            user_id=conv.user_id,
            title=conv.title,
            status=conv.status,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=msg_count or 0,
        ))

    return result
