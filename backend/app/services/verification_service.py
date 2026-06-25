"""
Verification Service
Uses Gemini to verify factual claims against retrieved evidence.
Implements multi-layer verification with source quality assessment,
the 1-or-2 Rule, language auditing, and methodology transparency.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any
import google.generativeai as genai
from app.config import get_settings
from app.services.claim_extractor import extract_json_from_text
from langsmith import traceable
import traceback

logger = logging.getLogger(__name__)
settings = get_settings()

VERIFY_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "verify_claims.txt"
REVIEW_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "peer_review.txt"
VALID_VERDICTS = {"True", "False", "Partially True", "Misleading", "Unverifiable"}


class VerificationService:
    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        self.verify_template = VERIFY_PROMPT_PATH.read_text(encoding="utf-8")
        self.review_template = REVIEW_PROMPT_PATH.read_text(encoding="utf-8")

    def _format_evidence(self, sources: List[Dict[str, Any]]) -> str:
        lines = []
        for i, src in enumerate(sources, 1):
            title = src.get("title", "Unknown")
            url = src.get("url", "")
            snippet = src.get("snippet", "")
            source_type = src.get("source_type", "web")
            reliability = src.get("reliability_score", "?")
            authority = src.get("authority_level", "unknown")
            lines.append(
                f"[{i}] {title}\n"
                f"    URL: {url}\n"
                f"    Type: {source_type} | Reliability: {reliability}/5 | Authority: {authority}\n"
                f"    Snippet: {snippet}\n"
            )
        return "\n".join(lines) if lines else "No evidence found."

    @traceable(run_type="chain", name="verify_claim")
    def verify_claim(
        self,
        claim: str,
        sources: List[Dict[str, Any]],
        category: str = "general_fact",
        source_quality_check: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Verify a single claim against provided evidence using multi-layer analysis.

        Returns:
            {
                "verdict": str,
                "confidence": float,
                "reason": str,
                "methodology": str,
                "source_quality_summary": str,
                "language_flags": [str],
                "suggested_correction": str or None,
                "sources_used": [url, ...],
            }
        """
        evidence_text = self._format_evidence(sources)

        # Add source quality context to the prompt
        quality_context = ""
        if source_quality_check:
            quality_context = (
                f"\n\nSOURCE QUALITY CHECK (1-or-2 Rule): "
                f"{'PASSES' if source_quality_check.get('passes') else 'FAILS'} — "
                f"{source_quality_check.get('reason', '')}"
            )

        prompt = (
            self.verify_template
            .replace("{claim}", claim)
            .replace("{evidence}", evidence_text + quality_context)
            .replace("{category}", category)
        )

        last_error = ""
        for attempt in range(3):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.1 + (attempt * 0.1), # Increase temperature on retries
                        max_output_tokens=2048,
                    ),
                )
                raw = response.text.strip()
                clean_json = extract_json_from_text(raw)
                result = json.loads(clean_json)

                # Sanitize and validate verdict
                verdict = result.get("verdict", "Unverifiable")
                if verdict not in VALID_VERDICTS:
                    verdict = "Unverifiable"

                confidence = float(result.get("confidence", 50))
                confidence = max(0.0, min(100.0, confidence))

                # If no evidence, force Unverifiable with capped confidence
                if not sources and verdict != "Unverifiable":
                    verdict = "Unverifiable"
                    confidence = min(confidence, 30.0)

                # If 1-or-2 Rule fails, cap confidence
                if source_quality_check and not source_quality_check.get("passes", False):
                    if verdict == "True":
                        confidence = min(confidence, 60.0)

                # Parse language flags
                language_flags = result.get("language_flags", [])
                if isinstance(language_flags, str):
                    language_flags = [language_flags] if language_flags else []

                return {
                    "verdict": verdict,
                    "confidence": confidence,
                    "reason": str(result.get("reason", "")).strip(),
                    "methodology": str(result.get("methodology", "")).strip(),
                    "source_quality_summary": str(result.get("source_quality_summary", "")).strip(),
                    "language_flags": language_flags,
                    "suggested_correction": result.get("suggested_correction"),
                    "sources_used": result.get("sources_used", []),
                }

            except json.JSONDecodeError as e:
                logger.warning(f"JSON parse error in verification for claim (attempt {attempt+1}): {claim[:60]} - {e}")
                last_error = f"JSON Parse Error: {e}"
            except Exception as e:
                logger.error(f"Verification error (attempt {attempt+1}): {traceback.format_exc()}")
                last_error = f"Verification Error: {e}"

        return {
            "verdict": "Unverifiable",
            "confidence": 0.0,
            "reason": f"Verification failed after 3 attempts. Last error: {last_error}",
            "methodology": f"Failed due to processing error: {last_error}",
            "source_quality_summary": "Data unavailable due to verification failure.",
            "language_flags": [],
            "suggested_correction": None,
            "sources_used": [],
        }

    @traceable(run_type="chain", name="peer_review")
    def peer_review(
        self,
        claim: str,
        initial_result: Dict[str, Any],
        sources: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Perform second-layer peer review of initial verification.
        Implements the Two-Layer Principle for bias removal.

        Returns:
            {
                "adjusted_verdict": str,
                "adjusted_confidence": float,
                "adjustment_reason": str,
                "review_notes": str,
            }
        """
        evidence_text = self._format_evidence(sources)

        prompt = (
            self.review_template
            .replace("{claim}", claim)
            .replace("{initial_verdict}", initial_result.get("verdict", "Unverifiable"))
            .replace("{initial_confidence}", str(initial_result.get("confidence", 0)))
            .replace("{initial_reason}", initial_result.get("reason", ""))
            .replace("{initial_methodology}", initial_result.get("methodology", ""))
            .replace("{evidence}", evidence_text)
        )

        last_error = ""
        for attempt in range(3):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.2 + (attempt * 0.1),
                        max_output_tokens=1024,
                    ),
                )
                raw = response.text.strip()
                clean_json = extract_json_from_text(raw)
                result = json.loads(clean_json)

                adjusted_verdict = result.get("adjusted_verdict", initial_result.get("verdict", "Unverifiable"))
                if adjusted_verdict not in VALID_VERDICTS:
                    adjusted_verdict = initial_result.get("verdict", "Unverifiable")

                adjusted_confidence = float(result.get("adjusted_confidence", initial_result.get("confidence", 50)))
                adjusted_confidence = max(0.0, min(100.0, adjusted_confidence))

                return {
                    "adjusted_verdict": adjusted_verdict,
                    "adjusted_confidence": adjusted_confidence,
                    "adjustment_reason": str(result.get("adjustment_reason", "")).strip(),
                    "review_notes": str(result.get("review_notes", "")).strip(),
                }

            except json.JSONDecodeError as e:
                logger.warning(f"JSON parse error in peer review for claim (attempt {attempt+1}): {claim[:60]} - {e}")
                last_error = f"JSON Parse Error: {e}"
            except Exception as e:
                logger.error(f"Peer review error (attempt {attempt+1}): {traceback.format_exc()}")
                last_error = f"Peer Review Error: {e}"

        # Fallback: keep initial verdict with explicit error note
        return {
            "adjusted_verdict": initial_result.get("verdict", "Unverifiable"),
            "adjusted_confidence": initial_result.get("confidence", 0),
            "adjustment_reason": f"Peer review failed after 3 attempts. Last error: {last_error}",
            "review_notes": f"Review process encountered an error: {last_error}",
        }
