"""
Search Service
Retrieves evidence for claims from the Triad of Sources:
  1. Primary sources: Government websites, official records
  2. Expert sources: Academic databases (PubMed, Semantic Scholar)
  3. Secondary sources: Wikipedia, reputable news, web search

Implements category-aware search strategies for optimal evidence retrieval.
"""

import logging
import httpx
from typing import List, Dict, Any, Optional
from duckduckgo_search import DDGS
import wikipediaapi

logger = logging.getLogger(__name__)

# Category-specific search strategies
# Values indicate relative priority for each source type (0 = skip, 1 = low, 2 = high)
CATEGORY_SEARCH_CONFIG = {
    # Original categories
    "statistical": {"pubmed": 1, "scholar": 1, "wiki": 1, "news": 2, "web": 1},
    "historical": {"pubmed": 0, "scholar": 1, "wiki": 2, "news": 1, "web": 1},
    "scientific": {"pubmed": 2, "scholar": 2, "wiki": 1, "news": 0, "web": 1},
    "geographic": {"pubmed": 0, "scholar": 0, "wiki": 2, "news": 1, "web": 2},
    "attribution": {"pubmed": 0, "scholar": 0, "wiki": 1, "news": 2, "web": 2},
    "legal": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 2, "web": 1},
    "economic": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 2, "web": 1},
    "general_fact": {"pubmed": 1, "scholar": 1, "wiki": 1, "news": 1, "web": 2},
    # Expanded categories
    "political": {"pubmed": 0, "scholar": 0, "wiki": 1, "news": 2, "web": 2},
    "technology": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 1, "web": 2},
    "medicine": {"pubmed": 2, "scholar": 2, "wiki": 1, "news": 1, "web": 0},
    "finance": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 2, "web": 1},
    "sports": {"pubmed": 0, "scholar": 0, "wiki": 2, "news": 2, "web": 1},
    "education": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 1, "web": 2},
    "environment": {"pubmed": 1, "scholar": 2, "wiki": 1, "news": 1, "web": 1},
    "entertainment": {"pubmed": 0, "scholar": 0, "wiki": 2, "news": 2, "web": 1},
    "business": {"pubmed": 0, "scholar": 0, "wiki": 1, "news": 2, "web": 2},
    "health": {"pubmed": 2, "scholar": 2, "wiki": 1, "news": 1, "web": 0},
    "social_issues": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 2, "web": 1},
    "military": {"pubmed": 0, "scholar": 1, "wiki": 2, "news": 2, "web": 0},
    "religion": {"pubmed": 0, "scholar": 1, "wiki": 2, "news": 0, "web": 1},
    "culture": {"pubmed": 0, "scholar": 0, "wiki": 2, "news": 1, "web": 2},
    "ai": {"pubmed": 0, "scholar": 2, "wiki": 1, "news": 1, "web": 1},
    "software_engineering": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 0, "web": 2},
    "mathematics": {"pubmed": 0, "scholar": 2, "wiki": 2, "news": 0, "web": 1},
    "psychology": {"pubmed": 2, "scholar": 2, "wiki": 1, "news": 0, "web": 0},
    "philosophy": {"pubmed": 0, "scholar": 1, "wiki": 2, "news": 0, "web": 1},
    "astronomy": {"pubmed": 0, "scholar": 2, "wiki": 2, "news": 0, "web": 1},
    "engineering": {"pubmed": 0, "scholar": 2, "wiki": 1, "news": 0, "web": 2},
    "agriculture": {"pubmed": 1, "scholar": 1, "wiki": 1, "news": 1, "web": 1},
    "linguistics": {"pubmed": 0, "scholar": 2, "wiki": 2, "news": 0, "web": 0},
    "other": {"pubmed": 0, "scholar": 1, "wiki": 1, "news": 1, "web": 2},
}


class SearchService:
    PUBMED_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    SEMANTIC_SCHOLAR_BASE = "https://api.semanticscholar.org/graph/v1"

    def __init__(self):
        self.wiki = wikipediaapi.Wikipedia(
            language="en",
            user_agent="YTFactChecker/2.0 (fact-checking research tool)",
        )

    # ------------------------------------------------------------------ #
    # DuckDuckGo — General Web
    # ------------------------------------------------------------------ #
    def _search_duckduckgo(self, query: str, max_results: int = 3) -> List[Dict]:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                    "source_type": "web",
                }
                for r in results
            ]
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed: {e}")
            return []

    # ------------------------------------------------------------------ #
    # DuckDuckGo — News Articles
    # ------------------------------------------------------------------ #
    def _search_news(self, query: str, max_results: int = 3) -> List[Dict]:
        """Search for recent news articles about the claim."""
        try:
            with DDGS() as ddgs:
                results = list(ddgs.news(query, max_results=max_results))
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("body", ""),
                    "source_type": "news",
                }
                for r in results
            ]
        except Exception as e:
            logger.warning(f"News search failed: {e}")
            return []

    # ------------------------------------------------------------------ #
    # DuckDuckGo — Fact-Check Sites
    # ------------------------------------------------------------------ #
    def _search_fact_checkers(self, query: str, max_results: int = 2) -> List[Dict]:
        """Search fact-checking organizations for prior verdicts."""
        fact_check_query = f"{query} site:snopes.com OR site:factcheck.org OR site:politifact.com OR site:fullfact.org"
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(fact_check_query, max_results=max_results))
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                    "source_type": "fact_checker",
                }
                for r in results
            ]
        except Exception as e:
            logger.warning(f"Fact-checker search failed: {e}")
            return []

    # ------------------------------------------------------------------ #
    # Wikipedia
    # ------------------------------------------------------------------ #
    def _search_wikipedia(self, query: str) -> List[Dict]:
        try:
            page = self.wiki.page(query)
            if not page.exists():
                # Try a simpler version of the query
                words = query.split()[:3]
                page = self.wiki.page(" ".join(words))

            if page.exists():
                summary = page.summary[:500]
                return [
                    {
                        "title": page.title,
                        "url": page.fullurl,
                        "snippet": summary,
                        "source_type": "wikipedia",
                    }
                ]
        except Exception as e:
            logger.warning(f"Wikipedia search failed: {e}")
        return []

    # ------------------------------------------------------------------ #
    # PubMed
    # ------------------------------------------------------------------ #
    def _search_pubmed(self, query: str, max_results: int = 2) -> List[Dict]:
        try:
            with httpx.Client(timeout=10.0) as client:
                search_resp = client.get(
                    f"{self.PUBMED_BASE}/esearch.fcgi",
                    params={
                        "db": "pubmed",
                        "term": query,
                        "retmax": max_results,
                        "retmode": "json",
                    },
                )
                search_resp.raise_for_status()
                ids = search_resp.json().get("esearchresult", {}).get("idlist", [])

                if not ids:
                    return []

                summary_resp = client.get(
                    f"{self.PUBMED_BASE}/esummary.fcgi",
                    params={
                        "db": "pubmed",
                        "id": ",".join(ids),
                        "retmode": "json",
                    },
                )
                summary_resp.raise_for_status()
                result_data = summary_resp.json().get("result", {})

                results = []
                for pmid in ids:
                    article = result_data.get(pmid, {})
                    title = article.get("title", "")
                    if title:
                        results.append({
                            "title": title,
                            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                            "snippet": article.get("source", "") + " — " + article.get("pubdate", ""),
                            "source_type": "pubmed",
                        })
                return results

        except Exception as e:
            logger.warning(f"PubMed search failed: {e}")
            return []

    # ------------------------------------------------------------------ #
    # Semantic Scholar
    # ------------------------------------------------------------------ #
    def _search_semantic_scholar(self, query: str, max_results: int = 2) -> List[Dict]:
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(
                    f"{self.SEMANTIC_SCHOLAR_BASE}/paper/search",
                    params={
                        "query": query,
                        "limit": max_results,
                        "fields": "title,url,abstract,year",
                    },
                )
                resp.raise_for_status()
                papers = resp.json().get("data", [])

                return [
                    {
                        "title": p.get("title", ""),
                        "url": p.get("url", f"https://www.semanticscholar.org/paper/{p.get('paperId', '')}"),
                        "snippet": (p.get("abstract") or "")[:300],
                        "source_type": "semantic_scholar",
                    }
                    for p in papers
                    if p.get("title")
                ]
        except Exception as e:
            logger.warning(f"Semantic Scholar search failed: {e}")
            return []

    # ------------------------------------------------------------------ #
    # Public API — Category-Aware Search
    # ------------------------------------------------------------------ #
    def search_evidence(
        self,
        claim: str,
        category: str = "general_fact",
        max_total: int = 7,
    ) -> List[Dict[str, Any]]:
        """
        Search all sources for evidence relevant to a claim.
        Uses category-aware search strategy to prioritize relevant source types.

        The Triad of Sources approach:
        1. Primary: Government sites, official records (via targeted web search)
        2. Expert: PubMed, Semantic Scholar, academic sources
        3. Secondary: Wikipedia, news, general web

        Also searches fact-checking sites for prior verdicts.

        Returns:
            List of {"title", "url", "snippet", "source_type"}
        """
        config = CATEGORY_SEARCH_CONFIG.get(category, CATEGORY_SEARCH_CONFIG["general_fact"])
        all_results: List[Dict] = []

        # Always check fact-checkers first (have they already verified this?)
        fact_check_results = self._search_fact_checkers(claim, max_results=2)
        all_results.extend(fact_check_results)

        # Wikipedia — reliable secondary
        if config.get("wiki", 0) > 0:
            all_results.extend(self._search_wikipedia(claim))

        # PubMed for scientific/health claims
        if config.get("pubmed", 0) > 0 and len(all_results) < max_total:
            all_results.extend(self._search_pubmed(claim, max_results=config["pubmed"]))

        # Semantic Scholar
        if config.get("scholar", 0) > 0 and len(all_results) < max_total:
            all_results.extend(self._search_semantic_scholar(claim, max_results=config["scholar"]))

        # News articles
        if config.get("news", 0) > 0 and len(all_results) < max_total:
            all_results.extend(self._search_news(claim, max_results=config["news"]))

        # Fill rest with web search
        remaining = max_total - len(all_results)
        if remaining > 0 and config.get("web", 0) > 0:
            all_results.extend(self._search_duckduckgo(claim, max_results=min(remaining + 1, config["web"] + 2)))

        # Deduplicate by URL and cap
        seen_urls = set()
        unique = []
        for r in all_results:
            url = r.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique.append(r)

        logger.info(
            f"Found {len(unique)} unique sources for claim "
            f"(category={category}): {[s['source_type'] for s in unique]}"
        )

        return unique[:max_total]
