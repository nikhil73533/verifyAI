"""
Chat Orchestrator
Routes chat messages through the appropriate processing pipeline
based on request classification.
"""

import logging
import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.core.enums import RequestType, MessageRole
from app.orchestration.identifier_service import IdentifierService
from app.db.models import Conversation, Message, Video
from app.services.pipeline_service import run_pipeline
from app.services.claim_extractor import ClaimExtractorService

import google.generativeai as genai
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ChatOrchestrator:
    """
    Orchestrates chat interactions by:
    1. Classifying the request type
    2. Routing to the appropriate handler
    3. Generating responses
    """

    def __init__(self):
        self.identifier = IdentifierService()
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.chat_model = genai.GenerativeModel("gemini-2.5-flash")

    def process_message(
        self,
        user_id: uuid.UUID,
        content: str,
        conversation_id: Optional[uuid.UUID],
        db: Session,
        has_attachments: bool = False,
    ) -> Dict[str, Any]:
        """
        Process a user message end-to-end.

        Returns:
            {
                "conversation_id": uuid,
                "user_message": Message,
                "assistant_message": Message,
                "request_type": str,
                "analysis_job_id": uuid or None,
            }
        """
        # Step 1: Get or create conversation
        conversation = self._get_or_create_conversation(user_id, conversation_id, content, db)

        # Step 2: Persist user message
        user_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER.value,
            content=content,
        )
        db.add(user_msg)
        db.flush()

        # Step 3: Classify request
        request_type = self.identifier.classify(content, has_attachments)
        logger.info(f"Request classified as: {request_type.value}")

        # Step 4: Route to handler
        analysis_job_id = None

        if request_type == RequestType.YOUTUBE_ANALYSIS:
            response_text, analysis_job_id = self._handle_youtube(content, db)
        elif request_type == RequestType.CLAIM_ANALYSIS:
            response_text = self._handle_claim_analysis(content)
        elif request_type == RequestType.EVIDENCE_UPLOAD:
            response_text = self._handle_evidence_upload(content)
        elif request_type == RequestType.MIXED:
            response_text, analysis_job_id = self._handle_mixed(content, db)
        else:
            response_text = self._handle_normal_query(content, conversation, db)

        # Step 5: Persist assistant message
        assistant_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT.value,
            content=response_text,
            video_id=analysis_job_id,
            metadata_json={"request_type": request_type.value},
        )
        db.add(assistant_msg)

        # Step 6: Update conversation title if it's the first message
        if conversation.title == "New Conversation":
            conversation.title = content[:80] + ("..." if len(content) > 80 else "")

        db.commit()

        return {
            "conversation_id": conversation.id,
            "user_message": user_msg,
            "assistant_message": assistant_msg,
            "request_type": request_type.value,
            "analysis_job_id": analysis_job_id,
        }

    # ─── Request Handlers ──────────────────────────────────────────────
    def _handle_youtube(self, content: str, db: Session) -> tuple:
        """Handle YouTube analysis requests."""
        url = self.identifier.extract_youtube_url(content)
        if not url:
            return "I couldn't find a valid YouTube URL in your message. Please share a YouTube link.", None

        # Create video record and start pipeline
        video = Video(youtube_url=url, status="PENDING")
        db.add(video)
        db.flush()

        response_text = (
            f"🎬 **Starting analysis** of YouTube video:\n"
            f"`{url}`\n\n"
            f"I'll extract claims from the transcript and verify each one against "
            f"multiple sources. This usually takes 2-5 minutes depending on video length.\n\n"
            f"📊 Job ID: `{video.id}`"
        )

        return response_text, video.id

    def _handle_claim_analysis(self, content: str) -> str:
        """Handle direct claim verification requests."""
        try:
            extractor = ClaimExtractorService()
            claims = extractor.extract_from_text(content)

            if not claims:
                return (
                    "I analyzed your message but couldn't extract specific claims to verify. "
                    "Could you rephrase it as a clear factual statement?"
                )

            claim_list = "\n".join(
                f"  {i+1}. **{c['claim']}** (Category: {c['category']}, Priority: {c['priority']})"
                for i, c in enumerate(claims[:10])
            )

            return (
                f"📋 **I found {len(claims)} claim(s) in your message:**\n\n"
                f"{claim_list}\n\n"
                f"I can verify these against multiple sources. "
                f"Would you like me to proceed with full verification?"
            )
        except Exception as e:
            logger.error(f"Claim analysis failed: {e}")
            return "I encountered an error analyzing your claims. Please try again."

    def _handle_evidence_upload(self, content: str) -> str:
        """Handle evidence file upload messages."""
        return (
            "📎 I received your uploaded file(s). I'll use these as additional evidence "
            "when verifying claims. You can now:\n\n"
            "1. Share a YouTube URL to analyze\n"
            "2. Type a claim to verify\n"
            "3. Ask me questions about the uploaded content"
        )

    def _handle_mixed(self, content: str, db: Session) -> tuple:
        """Handle mixed requests (e.g., YouTube URL + claim + file)."""
        url = self.identifier.extract_youtube_url(content)
        analysis_job_id = None

        if url:
            video = Video(youtube_url=url, status="PENDING")
            db.add(video)
            db.flush()
            analysis_job_id = video.id

        response_text = (
            "🔄 **I detected multiple request types in your message.**\n\n"
        )
        if url:
            response_text += f"📺 Starting YouTube analysis: `{url}`\n"
        response_text += (
            "I'll process all parts of your request and provide comprehensive results."
        )

        return response_text, analysis_job_id

    def _handle_normal_query(self, content: str, conversation: Conversation, db: Session) -> str:
        """Handle normal conversational queries using LLM."""
        try:
            # Build conversation context from recent messages
            recent_messages = (
                db.query(Message)
                .filter(Message.conversation_id == conversation.id)
                .order_by(Message.created_at.desc())
                .limit(10)
                .all()
            )
            recent_messages.reverse()

            # Build context for LLM
            system_prompt = (
                "You are an AI fact-checking assistant. You help users verify claims, "
                "analyze YouTube videos for factual accuracy, and provide evidence-based "
                "answers. Be helpful, accurate, and cite sources when possible. "
                "If the user shares a YouTube URL, tell them you can analyze it for claims. "
                "If they make a factual statement, offer to verify it."
            )

            messages_context = [f"System: {system_prompt}"]
            for msg in recent_messages:
                role = "User" if msg.role == "user" else "Assistant"
                messages_context.append(f"{role}: {msg.content}")
            messages_context.append(f"User: {content}")

            full_prompt = "\n\n".join(messages_context) + "\n\nAssistant:"

            response = self.chat_model.generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=2048,
                ),
            )
            return response.text.strip()

        except Exception as e:
            logger.error(f"Chat generation failed: {e}")
            return (
                "I'm here to help with fact-checking! You can:\n\n"
                "1. 📺 Share a YouTube URL for analysis\n"
                "2. ✅ Ask me to verify a factual claim\n"
                "3. 📎 Upload documents as evidence\n"
                "4. 💬 Ask me anything about fact-checking"
            )

    # ─── Helpers ───────────────────────────────────────────────────────
    def _get_or_create_conversation(
        self,
        user_id: uuid.UUID,
        conversation_id: Optional[uuid.UUID],
        content: str,
        db: Session,
    ) -> Conversation:
        """Get existing conversation or create a new one."""
        if conversation_id:
            conversation = (
                db.query(Conversation)
                .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
                .first()
            )
            if conversation:
                return conversation

        # Create new conversation
        conversation = Conversation(
            user_id=user_id,
            title=content[:80] + ("..." if len(content) > 80 else ""),
        )
        db.add(conversation)
        db.flush()
        return conversation
