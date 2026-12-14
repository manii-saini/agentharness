#!/usr/bin/env python3
"""Wikipedia search tool for Agent Harness Lab.

Searches for real information using Wikipedia's public API.
"""

import logging
import requests
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class WikipediaError(Exception):
    """Raised when Wikipedia search fails."""
    pass


def search(query: str, sentences: int = 3) -> Dict[str, Any]:
    """
    Search Wikipedia for a query and return a summary.

    Args:
        query: The search term or phrase.
        sentences: Number of sentences to return in the summary.

    Returns:
        Dict with 'success', 'data', or 'error' keys.
    """
    try:
        if not query or len(query) > 200:
            raise WikipediaError("Invalid query length")

        # Wikipedia API endpoint
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": query,
            "utf8": 1,
            "srlimit": 1,
        }

        headers = {
            "User-Agent": "Agent-Harness-Lab/1.0 (educational purpose)"
        }

        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()

        search_results = data.get("query", {}).get("search", [])
        if not search_results:
            return {
                "success": False,
                "data": None,
                "error": f"No Wikipedia results found for: {query}",
            }

        page_title = search_results[0]["title"]

        # Get the extract/summary of the page
        params2 = {
            "action": "query",
            "format": "json",
            "prop": "extracts",
            "explaintext": 1,
            "exsentences": sentences,
            "titles": page_title,
        }

        response2 = requests.get(url, params=params2, headers=headers, timeout=15)
        response2.raise_for_status()
        data2 = response2.json()

        pages = data2.get("query", {}).get("pages", {})
        if not pages:
            return {
                "success": False,
                "data": None,
                "error": "Failed to retrieve page content",
            }

        # Get the first page content
        page_id = list(pages.keys())[0]
        page_data = pages[page_id]

        extract = page_data.get("extract", "")
        if not extract:
            return {
                "success": False,
                "data": None,
                "error": f"No extract found for: {page_title}",
            }

        return {
            "success": True,
            "data": {
                "title": page_title,
                "summary": extract,
                "url": f"https://en.wikipedia.org/?curid={page_data.get('pageid', 0)}",
            },
            "error": None,
        }

    except requests.exceptions.Timeout:
        logger.error(f"Wikipedia search timeout for: {query}")
        return {
            "success": False,
            "data": None,
            "error": "Wikipedia search timed out. Please try again.",
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"Wikipedia request error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Wikipedia search failed: {str(e)}",
        }
    except Exception as e:
        logger.error(f"Unexpected Wikipedia error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Unexpected error: {str(e)}",
        }