"""
Source Quality Service
Evaluates the reliability, authority, and relevance of evidence sources.
Implements the "Triad of Sources" framework.
"""

import logging
from urllib.parse import urlparse
from typing import List, Dict, Any
from langsmith import traceable
import traceback

logger = logging.getLogger(__name__)

# Domain-based reliability scoring
# 5 = Official/Government primary sources
# 4 = Peer-reviewed academic / major encyclopedias
# 3 = Reputable news organizations / established non-profits
# 2 = General web / lesser-known sources
# 1 = Unvetted blogs / social media / unknown
DOMAIN_RELIABILITY: Dict[str, int] = {
    # Government / Official (Primary Sources - Level 5)
    ".gov": 5, ".gov.uk": 5, ".gov.in": 5, ".gov.au": 5,
    ".edu": 4, ".ac.uk": 4,
    "who.int": 5, "un.org": 5, "worldbank.org": 5, "imf.org": 5,
    "europa.eu": 5, "oecd.org": 5, "nasa.gov": 5, "cdc.gov": 5,
    "nih.gov": 5, "fda.gov": 5, "epa.gov": 5,

    # Academic / Peer-reviewed (Expert Sources - Level 4)
    "pubmed.ncbi.nlm.nih.gov": 5,
    "scholar.google.com": 4,
    "semanticscholar.org": 4,
    "nature.com": 4, "science.org": 4, "thelancet.com": 4,
    "nejm.org": 4, "bmj.com": 4, "pnas.org": 4,
    "arxiv.org": 3,  # preprints, not peer-reviewed

    # Encyclopedias (Secondary - Level 3-4)
    "wikipedia.org": 3,
    "britannica.com": 4,
    "encyclopedia.com": 3,

    # Major news / fact-checkers (Secondary - Level 3)
    "reuters.com": 3, "apnews.com": 3, "bbc.com": 3, "bbc.co.uk": 3,
    "nytimes.com": 3, "washingtonpost.com": 3, "theguardian.com": 3,
    "snopes.com": 3, "factcheck.org": 3, "politifact.com": 3,
    "fullfact.org": 3,

    # Think tanks / Non-profits (Expert - Level 3)
    "brookings.edu": 3, "rand.org": 3, "pewresearch.org": 4,
    "cfr.org": 3, "carnegieendowment.org": 3,
}

# Source type to authority level mapping
SOURCE_TYPE_AUTHORITY: Dict[str, str] = {
    "government": "primary",
    "official_record": "primary",
    "pubmed": "expert",
    "semantic_scholar": "expert",
    "academic": "expert",
    "wikipedia": "secondary",
    "encyclopedia": "secondary",
    "news": "secondary",
    "fact_checker": "secondary",
    "web": "secondary",
}


class SourceQualityService:
    @traceable(run_type="tool", name="score_source")
    def score_source(self, source: Dict[str, Any]) -> Dict[str, Any]:
        """
        Score a single source for reliability and classify its authority level.

        Returns enriched source dict with reliability_score and authority_level.
        """
        try:
            url = source.get("url", "")
            source_type = source.get("source_type", "web")
            reliability = self._get_reliability_score(url, source_type)
            authority = self._get_authority_level(url, source_type)

            return {
                **source,
                "reliability_score": reliability,
                "authority_level": authority,
                "is_relevant": True,  # Will be refined by verification
            }
        except Exception as e:
            logger.error(f"Error scoring source: {traceback.format_exc()}")
            return {
                **source,
                "reliability_score": 1,
                "authority_level": "secondary",
                "is_relevant": True,
            }

    def score_sources(self, sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Score all sources for a claim."""
        return [self.score_source(s) for s in sources]

    @traceable(run_type="tool", name="check_one_or_two_rule")
    def check_one_or_two_rule(self, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Apply the 1-or-2 Rule:
        - Confirmed if at least 1 authoritative primary source (reliability >= 4)
        - OR at least 2 independent secondary sources (reliability >= 3)

        Returns:
            {
                "passes": bool,
                "reason": str,
                "primary_count": int,
                "secondary_count": int,
            }
        """
        try:
            primary_sources = [s for s in sources if s.get("reliability_score", 0) >= 4]
            secondary_sources = [s for s in sources if s.get("reliability_score", 0) >= 3]

            if len(primary_sources) >= 1:
                return {
                    "passes": True,
                    "reason": f"Confirmed by {len(primary_sources)} primary/authoritative source(s)",
                    "primary_count": len(primary_sources),
                    "secondary_count": len(secondary_sources),
                }
            elif len(secondary_sources) >= 2:
                return {
                    "passes": True,
                    "reason": f"Confirmed by {len(secondary_sources)} independent secondary sources",
                    "primary_count": len(primary_sources),
                    "secondary_count": len(secondary_sources),
                }
            else:
                return {
                    "passes": False,
                    "reason": f"Insufficient sources: {len(primary_sources)} primary, {len(secondary_sources)} secondary (need 1 primary or 2+ secondary)",
                    "primary_count": len(primary_sources),
                    "secondary_count": len(secondary_sources),
                }
        except Exception as e:
            logger.error(f"Error checking 1-or-2 rule: {traceback.format_exc()}")
            return {
                "passes": False,
                "reason": f"Rule check failed due to error: {str(e)}",
                "primary_count": 0,
                "secondary_count": 0,
            }

    def get_avg_reliability(self, sources: List[Dict[str, Any]]) -> float:
        """Get average reliability score across all sources."""
        if not sources:
            return 0.0
        scores = [s.get("reliability_score", 1) for s in sources]
        return round(sum(scores) / len(scores), 2)

    def _get_reliability_score(self, url: str, source_type: str) -> int:
        """Determine reliability score from URL domain and source type."""
        if not url:
            return 1

        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower().replace("www.", "")
        except Exception:
            return 1

        # Check exact domain match first
        for known_domain, score in DOMAIN_RELIABILITY.items():
            if known_domain in domain:
                return score

        # Check TLD-based scoring
        if domain.endswith(".gov"):
            return 5
        if domain.endswith(".edu") or domain.endswith(".ac.uk"):
            return 4

        # Source-type fallback
        type_scores = {
            "pubmed": 5,
            "semantic_scholar": 4,
            "wikipedia": 3,
            "news": 3,
            "government": 5,
            "fact_checker": 3,
        }
        return type_scores.get(source_type, 2)

    def _get_authority_level(self, url: str, source_type: str) -> str:
        """Classify source as primary, expert, or secondary."""
        if not url:
            return "secondary"

        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower().replace("www.", "")
        except Exception:
            return "secondary"

        if domain.endswith(".gov") or "government" in source_type:
            return "primary"
        if source_type in ("pubmed", "semantic_scholar", "academic"):
            return "expert"
        if domain.endswith(".edu") or domain.endswith(".ac.uk"):
            return "expert"

        return SOURCE_TYPE_AUTHORITY.get(source_type, "secondary")
