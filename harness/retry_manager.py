#!/usr/bin/env python3
"""Retry Manager for Agent Harness Lab.

Manages retry logic for tool executions.
"""

import logging
from typing import Any, Dict, Optional

from models.schemas import HarnessConfig, ToolResult

# Module-level logger
logger = logging.getLogger(__name__)


class RetryManager:
    """Manages retry logic for failed tool executions."""

    def __init__(self, config: HarnessConfig = None):
        self.config = config or HarnessConfig()
        self.retry_count = 0
        self.max_retries = self.config.max_retries

    def should_retry(self, error: str, attempt: int) -> bool:
        """
        Determine if a tool execution should be retried.
        
        Args:
            error: The error message from the failed tool
            attempt: Current attempt number (0-based)
            
        Returns:
            True if should retry, False if should give up
        """
        if attempt >= self.max_retries:
            self.retry_count = self.max_retries
            logger.error(f"Max retries ({self.max_retries}) exceeded. Last error: {error}")
            return False

        self.retry_count = attempt + 1
        logger.info(f"Retry {attempt + 1}/{self.max_retries} for error: {error[:80]}")
        return True

    def retry_after_success(self, previous_error: str, new_result: Dict[str, Any]) -> bool:
        """
        Check if we should retry after a previous failure followed by a successful result.
        
        Args:
            previous_error: The error from the previous failed attempt
            new_result: The result from the current attempt
            
        Returns:
            True if should continue retrying
        """
        if new_result.get("success", False):
            # Success after failure - good, no need to retry
            logger.info("Success after previous failure")
            return False
        return False

    def get_retry_count(self) -> int:
        """Get the total number of retries that occurred."""
        return self.retry_count