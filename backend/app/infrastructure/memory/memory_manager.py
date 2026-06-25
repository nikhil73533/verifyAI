"""
Memory Architecture: Memory Manager
Coordinates Working, Episodic, and Semantic memory layers.
Responsible for retrieval, context merging, and ranking.
"""

import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.infrastructure.memory.working_memory import WorkingMemory, get_working_memory
from app.infrastructure.memory.episodic_memory import EpisodicMemory
from app.infrastructure.memory.semantic_memory import SemanticMemory

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    Unified interface for all memory layers.

    Provides:
      - Context assembly for claim verification (merge all relevant memory)
      - Intelligent retrieval routing
      - Context ranking and deduplication
    """

    def __init__(self):
        self.working: WorkingMemory = get_working_memory()
        self.episodic: EpisodicMemory = EpisodicMemory()
        self.semantic: SemanticMemory = SemanticMemory()

    # ─── Session Management ────────────────────────────────────────────

    def start_session(self, session_id: str, source: Optional[str] = None, job_id: Optional[str] = None):
        """Initialize a new working memory session."""
        self.working.set_analysis_job(session_id, job_id, source)
        logger.info(f"[MemoryManager] Started session {session_id[:8]} — source: {source}")

    def store_extracted_claims(self, session_id: str, claims: List[Dict[str, Any]]):
        """Store extracted claims in working memory."""
        self.working.set_extracted_claims(session_id, claims)

    def get_extracted_claims(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all claims extracted in current session."""
        return self.working.get_extracted_claims(session_id)

    def select_claims_for_verification(self, session_id: str, claim_ids: List[str]):
        """Mark claims as selected by the user for verification."""
        self.working.select_claims(session_id, claim_ids)

    def get_selected_claims(self, session_id: str) -> List[Dict[str, Any]]:
        """Get only the user-selected claims."""
        return self.working.get_selected_claims(session_id)

    # ─── Context Retrieval ─────────────────────────────────────────────

    def retrieve_context_for_claim(
        self,
        claim_text: str,
        session_id: str,
        db: Optional[Session] = None,
        semantic_top_k: int = 3,
        episodic_limit: int = 2,
    ) -> Dict[str, Any]:
        """
        Assemble full context for verifying a claim by merging all memory layers.

        Returns:
            {
                "semantic_chunks": [...],    ← RAG retrieval results
                "past_verdicts": [...],       ← Episodic memory matches
                "working_context": [...],     ← Current session context
                "merged_context": str,        ← Ready-to-use context string for LLM
            }
        """
        # Semantic memory retrieval (FAISS)
        semantic_chunks = self.semantic.retrieve(claim_text, top_k=semantic_top_k)
        self.working.set_retrieval_context(session_id, semantic_chunks)

        # Episodic memory (past verdicts)
        past_verdicts = []
        if db:
            try:
                past_verdicts = self.episodic.get_past_verdicts_for_claim(
                    claim_text, db, limit=episodic_limit
                )
            except Exception as e:
                logger.warning(f"Episodic memory retrieval failed: {e}")

        # Working memory context (current session)
        working_context = self.working.get_retrieval_context(session_id)

        # Merge and rank all context
        merged_context = self._merge_context(
            claim_text, semantic_chunks, past_verdicts, working_context
        )

        return {
            "semantic_chunks": semantic_chunks,
            "past_verdicts": past_verdicts,
            "working_context": working_context,
            "merged_context": merged_context,
        }

    def retrieve_for_query(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant document chunks for a knowledge/document query."""
        return self.semantic.retrieve(query, top_k=top_k)

    # ─── Document Storage ──────────────────────────────────────────────

    def ingest_document(self, file_path: str, session_id: str, filename: Optional[str] = None) -> Dict[str, Any]:
        """Ingest a document into semantic memory and track in working memory."""
        doc_info = self.semantic.store_document(file_path, filename)
        self.working.set_active_document(session_id, doc_info)
        return doc_info

    def ingest_text(self, text: str, session_id: str, source_name: str = "text") -> Dict[str, Any]:
        """Ingest raw text into semantic memory."""
        doc_info = self.semantic.store_text(text, source_name)
        self.working.set_active_document(session_id, doc_info)
        return doc_info

    # ─── Internal ──────────────────────────────────────────────────────

    def _merge_context(
        self,
        claim_text: str,
        semantic_chunks: List[Dict[str, Any]],
        past_verdicts: List[Dict[str, Any]],
        working_context: List[Dict[str, Any]],
    ) -> str:
        """
        Merge multiple context sources into a single string for LLM consumption.
        Ranked by relevance: semantic > episodic > working.
        """
        parts = []

        if semantic_chunks:
            parts.append("=== Relevant Document Content ===")
            for chunk in semantic_chunks[:3]:
                source = chunk.get("filename", "Unknown source")
                text = chunk.get("text", "")[:500]
                parts.append(f"[Source: {source}]\n{text}")

        if past_verdicts:
            parts.append("\n=== Past Verification Results ===")
            for pv in past_verdicts:
                parts.append(
                    f"Claim: {pv.get('claim_text', '')[:200]}\n"
                    f"Verdict: {pv.get('verdict')} (confidence: {pv.get('confidence', 0):.0f}%)\n"
                    f"Explanation: {pv.get('explanation', '')[:200]}"
                )

        return "\n\n".join(parts) if parts else ""

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get complete summary of current session."""
        summary = self.working.get_session_summary(session_id)
        summary["semantic_stats"] = self.semantic.get_stats()
        return summary
