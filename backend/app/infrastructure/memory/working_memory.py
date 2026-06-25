"""
Memory Architecture: Working Memory
Stores the current session state: selected claims, retrieval context, active documents.
In-memory only (cleared on server restart). Per-session isolation via session_id.
"""

import logging
import time
from typing import Dict, Any, List, Optional
from threading import Lock

logger = logging.getLogger(__name__)

# Maximum age for a working memory session before cleanup (24 hours)
MAX_AGE_SECONDS = 86400


class WorkingMemory:
    """
    Ephemeral in-memory store for the current user session.

    Tracks:
      - extracted_claims: List of claims extracted in this session
      - selected_claim_ids: Set of claim IDs the user selected
      - retrieval_context: Most recent RAG retrieval results
      - active_documents: Documents ingested in this session
      - analysis_job_id: Current analysis job being tracked
    """

    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()

    def _get_or_create(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = {
                    "created_at": time.time(),
                    "updated_at": time.time(),
                    "extracted_claims": [],
                    "selected_claim_ids": set(),
                    "retrieval_context": [],
                    "active_documents": [],
                    "analysis_job_id": None,
                    "source_description": None,
                }
            return self._sessions[session_id]

    def set_extracted_claims(self, session_id: str, claims: List[Dict[str, Any]]):
        """Store newly extracted claims for this session."""
        session = self._get_or_create(session_id)
        with self._lock:
            session["extracted_claims"] = claims
            session["selected_claim_ids"] = set()  # Reset selection
            session["updated_at"] = time.time()
        logger.info(f"[WorkingMemory] Stored {len(claims)} claims for session {session_id[:8]}")

    def get_extracted_claims(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all extracted claims for this session."""
        session = self._get_or_create(session_id)
        return session["extracted_claims"]

    def select_claims(self, session_id: str, claim_ids: List[str]):
        """Mark specific claims as selected for verification."""
        session = self._get_or_create(session_id)
        with self._lock:
            session["selected_claim_ids"] = set(claim_ids)
            session["updated_at"] = time.time()

    def get_selected_claims(self, session_id: str) -> List[Dict[str, Any]]:
        """Get the claims that have been selected for verification."""
        session = self._get_or_create(session_id)
        selected_ids = session["selected_claim_ids"]
        return [c for c in session["extracted_claims"] if c.get("id") in selected_ids]

    def set_retrieval_context(self, session_id: str, context: List[Dict[str, Any]]):
        """Store the latest RAG retrieval results."""
        session = self._get_or_create(session_id)
        with self._lock:
            session["retrieval_context"] = context
            session["updated_at"] = time.time()

    def get_retrieval_context(self, session_id: str) -> List[Dict[str, Any]]:
        """Get the latest RAG retrieval context."""
        session = self._get_or_create(session_id)
        return session.get("retrieval_context", [])

    def set_active_document(self, session_id: str, doc_info: Dict[str, Any]):
        """Record a document that was ingested in this session."""
        session = self._get_or_create(session_id)
        with self._lock:
            session["active_documents"].append(doc_info)
            session["updated_at"] = time.time()

    def set_analysis_job(self, session_id: str, job_id: Optional[str], source: Optional[str] = None):
        """Set the current analysis job ID."""
        session = self._get_or_create(session_id)
        with self._lock:
            session["analysis_job_id"] = job_id
            session["source_description"] = source
            session["updated_at"] = time.time()

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get a summary of the current session state."""
        session = self._get_or_create(session_id)
        return {
            "session_id": session_id,
            "claim_count": len(session["extracted_claims"]),
            "selected_count": len(session["selected_claim_ids"]),
            "document_count": len(session["active_documents"]),
            "has_retrieval_context": len(session["retrieval_context"]) > 0,
            "analysis_job_id": session["analysis_job_id"],
            "source_description": session["source_description"],
        }

    def clear(self, session_id: str):
        """Clear a session (new chat)."""
        with self._lock:
            self._sessions.pop(session_id, None)

    def cleanup_old_sessions(self):
        """Remove sessions older than MAX_AGE_SECONDS."""
        now = time.time()
        with self._lock:
            expired = [
                sid for sid, session in self._sessions.items()
                if now - session["updated_at"] > MAX_AGE_SECONDS
            ]
            for sid in expired:
                del self._sessions[sid]
        if expired:
            logger.info(f"[WorkingMemory] Cleaned up {len(expired)} expired sessions")


# Singleton instance
_working_memory = WorkingMemory()


def get_working_memory() -> WorkingMemory:
    return _working_memory
