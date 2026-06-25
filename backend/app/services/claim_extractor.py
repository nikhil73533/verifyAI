"""
Claim Extractor Service
Uses Gemini to extract, categorize, and triage verifiable factual claims
from transcript chunks following a professional fact-checking methodology.

Implements a multi-tier fallback strategy:
  1. Verifiable claims (highest priority)
  2. Factual statements
  3. Assertions and opinions with factual components
  4. Key informational sentences (last resort)
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any
import google.generativeai as genai
from app.config import get_settings
from langsmith import traceable

logger = logging.getLogger(__name__)
settings = get_settings()

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "extract_claims.txt"
FALLBACK_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "extract_fallback.txt"

# ─── Expanded Category Set ─────────────────────────────────────────────
# 25+ categories to ensure almost every statement can be classified
VALID_CATEGORIES = {
    # Original categories
    "statistical", "historical", "scientific", "geographic",
    "attribution", "legal", "economic", "general_fact",
    # Expanded categories
    "politics", "political", "finance", "technology", "science", "health",
    "climate", "law", "education", "sports", "entertainment",
    "business", "ai", "cybersecurity", "startups", "real_estate",
    "social_issues", "military", "religion", "culture", "medicine",
    "software_engineering", "mathematics", "psychology", "philosophy",
    "linguistics", "astronomy", "engineering", "agriculture",
    # Catch-all
    "other",
}



def extract_json_from_text(text: str) -> str:
    """Extracts JSON substring from text by finding the first '{' or '[' and last '}' or ']'."""
    first_dict = text.find('{')
    first_list = text.find('[')
    if first_dict == -1 and first_list == -1:
        return text.strip()
    if first_dict == -1:
        start_idx = first_list
    elif first_list == -1:
        start_idx = first_dict
    else:
        start_idx = min(first_dict, first_list)

    last_dict = text.rfind('}')
    last_list = text.rfind(']')
    if last_dict == -1 and last_list == -1:
        return text.strip()
    if last_dict == -1:
        end_idx = last_list
    elif last_list == -1:
        end_idx = last_dict
    else:
        end_idx = max(last_dict, last_list)

    if end_idx < start_idx:
        return text.strip()
    return text[start_idx:end_idx + 1].strip()


def _split_into_sentences(text: str) -> List[str]:
    """Basic sentence splitter for fallback extraction."""
    import re
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if len(s.strip()) >= 15]


class ClaimExtractorService:
    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        self.system_prompt = PROMPT_PATH.read_text(encoding="utf-8")

        # Load fallback prompt if available
        self.fallback_prompt = None
        if FALLBACK_PROMPT_PATH.exists():
            self.fallback_prompt = FALLBACK_PROMPT_PATH.read_text(encoding="utf-8")

    # ─── Primary Extraction ────────────────────────────────────────────
    def extract_from_chunk(self, chunk: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract, categorize, and triage factual claims from a single chunk.

        Uses a multi-tier approach:
          Tier 1: Full LLM extraction with expanded categories
          Tier 2: Fallback LLM extraction (relaxed criteria)
          Tier 3: Sentence-level fact detection (last resort)

        Args:
            chunk: {"chunk_text": str, "start_time": float}

        Returns:
            List of enriched claim dicts with category, priority, etc.
        """
        # Tier 1: Standard extraction
        claims = self._tier1_extract(chunk)
        if claims:
            return claims

        # Tier 2: Fallback extraction with relaxed criteria
        logger.info(f"Tier 1 returned empty for chunk at {chunk.get('start_time', 0)}s — trying Tier 2")
        claims = self._tier2_fallback_extract(chunk)
        if claims:
            return claims

        # Tier 3: Sentence-level extraction (last resort)
        logger.info(f"Tier 2 returned empty — using Tier 3 sentence extraction")
        return self._tier3_sentence_extract(chunk)

    @traceable(run_type="chain", name="tier1_extract")
    def _tier1_extract(self, chunk: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Standard LLM-based claim extraction."""
        user_input = json.dumps(chunk, ensure_ascii=False)
        prompt = f"{self.system_prompt}\n\nINPUT:\n{user_input}"

        try:
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,
                    max_output_tokens=4096,
                ),
            )
            raw = response.text.strip()
            clean_json = extract_json_from_text(raw)
            claims = json.loads(clean_json)

            if not isinstance(claims, list):
                return []

            return self._validate_claims(claims, chunk)

        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse error in Tier 1 extraction: {e}")
            return []
        except Exception as e:
            logger.error(f"Tier 1 extraction error: {e}")
            return []

    @traceable(run_type="chain", name="tier2_fallback_extract")
    def _tier2_fallback_extract(self, chunk: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Fallback extraction with relaxed criteria.
        Asks the LLM to extract ANY factual statements, assertions, opinions
        with factual components, statistics, dates, events, or relationships.
        """
        chunk_text = chunk.get("chunk_text", "")
        start_time = chunk.get("start_time", 0)

        fallback_prompt = self.fallback_prompt or self._get_inline_fallback_prompt()

        prompt = f"{fallback_prompt}\n\nINPUT TEXT:\n{chunk_text}\n\nSTART_TIME: {start_time}"

        try:
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,  # Slightly higher for broader extraction
                    max_output_tokens=4096,
                ),
            )
            raw = response.text.strip()
            clean_json = extract_json_from_text(raw)
            claims = json.loads(clean_json)

            if not isinstance(claims, list):
                return []

            return self._validate_claims(claims, chunk, min_length=8)

        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse error in Tier 2 extraction: {e}")
            return []
        except Exception as e:
            logger.error(f"Tier 2 extraction error: {e}")
            return []

    def _tier3_sentence_extract(self, chunk: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Last resort: Split text into sentences and treat substantial ones
        as potential claims with low confidence.
        """
        chunk_text = chunk.get("chunk_text", "")
        start_time = chunk.get("start_time", 0)

        sentences = _split_into_sentences(chunk_text)
        claims = []

        for sentence in sentences[:5]:  # Cap at 5 per chunk for last resort
            # Skip very short or purely conversational sentences
            if len(sentence.split()) < 5:
                continue

            claims.append({
                "claim": sentence,
                "timestamp": float(start_time),
                "category": "other",
                "priority": 1,  # Low priority — these are unverified extractions
                "has_absolutist_language": False,
                "check_approach": "Extracted as key sentence — requires manual classification",
            })

        return claims

    # ─── Validation ────────────────────────────────────────────────────
    def _validate_claims(
        self,
        claims: List[Any],
        chunk: Dict[str, Any],
        min_length: int = 10,
    ) -> List[Dict[str, Any]]:
        """Validate and enrich extracted claims with expanded category support."""
        validated = []
        for item in claims:
            if not isinstance(item, dict) or "claim" not in item:
                continue

            claim_text = str(item["claim"]).strip()
            if not claim_text or len(claim_text) < min_length:
                continue

            # Normalize category — accept any of the 25+ categories
            category = str(item.get("category", "other")).lower().strip()
            category = category.replace(" ", "_").replace("-", "_")
            if category not in VALID_CATEGORIES:
                category = "other"

            priority = int(item.get("priority", 3))
            priority = max(1, min(5, priority))

            validated.append({
                "claim": claim_text,
                "timestamp": float(item.get("timestamp", chunk.get("start_time", 0))),
                "category": category,
                "priority": priority,
                "has_absolutist_language": bool(item.get("has_absolutist_language", False)),
                "check_approach": str(item.get("check_approach", "")).strip()[:500],
            })

        return validated

    # ─── Inline Fallback Prompt ────────────────────────────────────────
    @staticmethod
    def _get_inline_fallback_prompt() -> str:
        """Inline fallback prompt used when extract_fallback.txt doesn't exist."""
        return """ROLE: You are an information extraction specialist. Your goal is to find
ANY meaningful factual content in the given text — even if it's not easily verifiable.

EXTRACT ALL OF THE FOLLOWING:
- Facts (e.g., "Python was created by Guido van Rossum")
- Assertions (e.g., "AI will replace most jobs by 2030")
- Statistics (e.g., "70% of users prefer dark mode")
- Dates and events (e.g., "The company was founded in 2015")
- Relationships (e.g., "Tesla is owned by Elon Musk")
- Opinions with factual components (e.g., "JavaScript is the most popular programming language")
- Named entities with attributes (e.g., "Mount Everest is 8,849 meters tall")

CATEGORIES (pick the best fit):
political, science, scientific, technology, medicine, finance, sports, education,
history, historical, geography, geographic, environment, entertainment, business,
health, legal, social_issues, economics, economic, military, religion, culture,
ai, software_engineering, mathematics, psychology, philosophy, statistics,
statistical, attribution, astronomy, engineering, agriculture, general_fact, other

DO NOT skip content just because it's hard to verify.
DO NOT return an empty list unless the text is truly meaningless filler (greetings, transitions only).

OUTPUT FORMAT (strict JSON array):
[
  {
    "claim": "Complete, self-contained statement",
    "timestamp": 0.0,
    "category": "technology",
    "priority": 2,
    "has_absolutist_language": false,
    "check_approach": "How to verify this"
  }
]

Return ONLY valid JSON. No markdown, no explanations."""

    # ─── Batch Extraction ──────────────────────────────────────────────
    def extract_from_chunks(
        self,
        chunks: List[Dict[str, Any]],
        max_claims: int = None,
    ) -> List[Dict[str, Any]]:
        """
        Extract claims from all chunks with deduplication and priority-based triage.

        Phase 1 of the fact-checking pipeline:
        1. Extract claims from each chunk (multi-tier)
        2. Deduplicate
        3. Sort by priority (highest first)
        4. Return top N claims

        Returns:
            List of enriched claim dicts sorted by priority.
        """
        max_claims = max_claims or settings.MAX_CLAIMS_PER_VIDEO
        all_claims: List[Dict[str, Any]] = []

        for i, chunk in enumerate(chunks):
            logger.info(f"Extracting claims from chunk {i+1}/{len(chunks)}")
            try:
                extracted = self.extract_from_chunk(chunk)
                all_claims.extend(extracted)
            except Exception as e:
                logger.error(f"Failed to extract from chunk {i+1}: {e}")
                continue  # Never stop the pipeline for a single chunk failure

        # Deduplication: remove near-duplicates using normalized text
        seen = set()
        unique_claims = []
        for claim in all_claims:
            # Normalize for dedup: lowercase, strip punctuation
            key = "".join(c for c in claim["claim"].lower() if c.isalnum() or c.isspace()).strip()
            if key not in seen:
                seen.add(key)
                unique_claims.append(claim)

        # Sort by priority (highest first), then by timestamp
        unique_claims.sort(key=lambda c: (-c.get("priority", 3), c.get("timestamp", 0)))

        total_extracted = len(all_claims)
        after_triage = min(len(unique_claims), max_claims)

        logger.info(
            f"Extracted {total_extracted} total claims → "
            f"{len(unique_claims)} unique → "
            f"returning top {after_triage} by priority"
        )

        return unique_claims[:max_claims]

    # ─── Text-Only Extraction (for non-YouTube content) ────────────────
    def extract_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract claims from raw text (not a transcript).
        Used for direct text analysis and chat-based claim extraction.
        """
        # Create a synthetic chunk
        chunk = {"chunk_text": text, "start_time": 0.0}
        return self.extract_from_chunk(chunk)
