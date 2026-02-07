"""Retry-capable wrappers around CrewAI tools for graceful degradation."""
import time
import logging

from crewai_tools import SerperDevTool, ScrapeWebsiteTool
from atlas.tools.reddit_search_tool import RedditSearchTool
from atlas.tools.bluesky_search_tool import BlueskySearchTool

logger = logging.getLogger("atlas.tools")

MAX_RETRIES = 2
BACKOFF_BASE = 2  # seconds


class ResilientSerperTool(SerperDevTool):
    """SerperDevTool wrapper with retry logic and graceful failure."""

    def _run(self, *args, **kwargs) -> str:
        last_err = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                return super()._run(*args, **kwargs)
            except Exception as e:
                last_err = e
                if attempt < MAX_RETRIES:
                    wait = BACKOFF_BASE * (2 ** attempt)
                    logger.warning(
                        "SerperDevTool attempt %d/%d failed: %s. Retrying in %ds...",
                        attempt + 1, MAX_RETRIES + 1, e, wait,
                    )
                    time.sleep(wait)

        logger.error("SerperDevTool failed after %d attempts: %s", MAX_RETRIES + 1, last_err)
        search_query = args[0] if args else kwargs.get("search_query", "unknown")
        return (
            f"[SEARCH UNAVAILABLE] Web search for '{search_query}' failed after "
            f"{MAX_RETRIES + 1} attempts: {last_err}. "
            f"Continue analysis using other available data sources."
        )


class ResilientScrapeTool(ScrapeWebsiteTool):
    """ScrapeWebsiteTool wrapper with retry logic and graceful failure."""

    def _run(self, *args, **kwargs) -> str:
        last_err = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                return super()._run(*args, **kwargs)
            except Exception as e:
                last_err = e
                if attempt < MAX_RETRIES:
                    wait = BACKOFF_BASE * (2 ** attempt)
                    logger.warning(
                        "ScrapeWebsiteTool attempt %d/%d failed: %s. Retrying in %ds...",
                        attempt + 1, MAX_RETRIES + 1, e, wait,
                    )
                    time.sleep(wait)

        logger.error("ScrapeWebsiteTool failed after %d attempts: %s", MAX_RETRIES + 1, last_err)
        url = args[0] if args else kwargs.get("website_url", "unknown")
        return (
            f"[SCRAPE FAILED] Could not scrape '{url}' after "
            f"{MAX_RETRIES + 1} attempts: {last_err}. "
            f"Skip this feed and continue with remaining sources."
        )


class ResilientRedditTool(RedditSearchTool):
    """RedditSearchTool wrapper with retry logic and graceful failure."""

    def _run(self, *args, **kwargs) -> str:
        last_err = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                return super()._run(*args, **kwargs)
            except Exception as e:
                last_err = e
                if attempt < MAX_RETRIES:
                    wait = BACKOFF_BASE * (2 ** attempt)
                    logger.warning(
                        "RedditSearchTool attempt %d/%d failed: %s. Retrying in %ds...",
                        attempt + 1, MAX_RETRIES + 1, e, wait,
                    )
                    time.sleep(wait)

        logger.error("RedditSearchTool failed after %d attempts: %s", MAX_RETRIES + 1, last_err)
        query = args[0] if args else kwargs.get("query", "unknown")
        return (
            f"[REDDIT UNAVAILABLE] Reddit search for '{query}' failed after "
            f"{MAX_RETRIES + 1} attempts: {last_err}. "
            f"Continue analysis using other available data sources."
        )


class ResilientBlueskyTool(BlueskySearchTool):
    """BlueskySearchTool wrapper with retry logic and graceful failure."""

    def _run(self, *args, **kwargs) -> str:
        last_err = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                return super()._run(*args, **kwargs)
            except Exception as e:
                last_err = e
                if attempt < MAX_RETRIES:
                    wait = BACKOFF_BASE * (2 ** attempt)
                    logger.warning(
                        "BlueskySearchTool attempt %d/%d failed: %s. Retrying in %ds...",
                        attempt + 1, MAX_RETRIES + 1, e, wait,
                    )
                    time.sleep(wait)

        logger.error("BlueskySearchTool failed after %d attempts: %s", MAX_RETRIES + 1, last_err)
        query = args[0] if args else kwargs.get("query", "unknown")
        return (
            f"[BLUESKY UNAVAILABLE] Bluesky search for '{query}' failed after "
            f"{MAX_RETRIES + 1} attempts: {last_err}. "
            f"Continue analysis using other available data sources."
        )
