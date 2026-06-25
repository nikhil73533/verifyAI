"""
Scraper Tool — Internet Scraping Service
A completely separate, fault-tolerant module for scraping web content.

This module is OPTIONAL. Its failure should NEVER crash the application.
All operations are wrapped in try/except with structured logging.
"""

import time
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)


# ─── Configuration ─────────────────────────────────────────────────────
@dataclass
class ScraperConfig:
    """Configuration for a scraping task."""
    url: str
    timeout_seconds: float = 15.0
    max_retries: int = 3
    backoff_factor: float = 1.5  # Exponential backoff multiplier
    headers: Dict[str, str] = field(default_factory=lambda: {
        "User-Agent": "YTFactChecker/2.0 (fact-checking research tool)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    # CSS selectors or extraction rules
    extract_title: bool = True
    extract_body_text: bool = True
    max_content_length: int = 5000  # Characters


@dataclass
class ScrapedContent:
    """Result of a scraping operation."""
    url: str
    title: Optional[str] = None
    body_text: Optional[str] = None
    status_code: Optional[int] = None
    success: bool = False
    error: Optional[str] = None
    elapsed_ms: float = 0.0


# ─── Scraper Service ──────────────────────────────────────────────────
class ScraperService:
    """
    Fault-tolerant web scraper with retry mechanism and exponential backoff.

    Usage:
        scraper = ScraperService()
        result = scraper.scrape(ScraperConfig(url="https://example.com"))
        if result.success:
            print(result.body_text)
    """

    def scrape(self, config: ScraperConfig) -> ScrapedContent:
        """
        Scrape a URL with retry and exponential backoff.
        NEVER raises exceptions — always returns ScrapedContent.
        """
        last_error = None

        for attempt in range(1, config.max_retries + 1):
            try:
                result = self._attempt_scrape(config, attempt)
                if result.success:
                    return result
                last_error = result.error
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Scrape attempt {attempt}/{config.max_retries} failed for {config.url}: {e}")

            # Exponential backoff before retry
            if attempt < config.max_retries:
                wait_time = config.backoff_factor ** attempt
                logger.info(f"Retrying in {wait_time:.1f}s...")
                time.sleep(wait_time)

        logger.error(f"All {config.max_retries} scrape attempts failed for {config.url}")
        return ScrapedContent(
            url=config.url,
            success=False,
            error=f"All {config.max_retries} attempts failed. Last error: {last_error}",
        )

    def scrape_multiple(self, configs: List[ScraperConfig]) -> List[ScrapedContent]:
        """
        Scrape multiple URLs. Skip failures and continue.
        NEVER crashes even if all URLs fail.
        """
        results = []
        for config in configs:
            try:
                result = self.scrape(config)
                results.append(result)
            except Exception as e:
                logger.exception(f"Unexpected error scraping {config.url}: {e}")
                results.append(ScrapedContent(
                    url=config.url,
                    success=False,
                    error=f"Unexpected error: {str(e)}",
                ))
        return results

    def _attempt_scrape(self, config: ScraperConfig, attempt: int) -> ScrapedContent:
        """Single scrape attempt."""
        start_time = time.monotonic()

        try:
            with httpx.Client(timeout=config.timeout_seconds, follow_redirects=True) as client:
                response = client.get(config.url, headers=config.headers)

            elapsed_ms = (time.monotonic() - start_time) * 1000

            if response.status_code >= 400:
                return ScrapedContent(
                    url=config.url,
                    status_code=response.status_code,
                    success=False,
                    error=f"HTTP {response.status_code}",
                    elapsed_ms=elapsed_ms,
                )

            # Extract content
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                # Return raw text for non-HTML
                return ScrapedContent(
                    url=config.url,
                    body_text=response.text[:config.max_content_length],
                    status_code=response.status_code,
                    success=True,
                    elapsed_ms=elapsed_ms,
                )

            # Simple HTML text extraction (no BeautifulSoup dependency)
            title, body_text = self._extract_from_html(response.text, config)

            return ScrapedContent(
                url=config.url,
                title=title,
                body_text=body_text[:config.max_content_length] if body_text else None,
                status_code=response.status_code,
                success=True,
                elapsed_ms=elapsed_ms,
            )

        except httpx.TimeoutException:
            elapsed_ms = (time.monotonic() - start_time) * 1000
            return ScrapedContent(
                url=config.url,
                success=False,
                error=f"Timeout after {config.timeout_seconds}s",
                elapsed_ms=elapsed_ms,
            )
        except httpx.ConnectError as e:
            return ScrapedContent(
                url=config.url,
                success=False,
                error=f"Connection error: {str(e)}",
            )
        except Exception as e:
            return ScrapedContent(
                url=config.url,
                success=False,
                error=f"Unexpected: {str(e)}",
            )

    @staticmethod
    def _extract_from_html(html: str, config: ScraperConfig) -> tuple:
        """
        Simple HTML text extraction without external dependencies.
        Strips tags and extracts title and body text.
        """
        import re

        title = None
        body_text = None

        if config.extract_title:
            title_match = re.search(r'<title[^>]*>(.*?)</title>', html, re.IGNORECASE | re.DOTALL)
            if title_match:
                title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()

        if config.extract_body_text:
            # Remove script and style tags
            clean = re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', '', html, flags=re.IGNORECASE | re.DOTALL)
            # Remove HTML tags
            clean = re.sub(r'<[^>]+>', ' ', clean)
            # Collapse whitespace
            clean = re.sub(r'\s+', ' ', clean).strip()
            body_text = clean

        return title, body_text
