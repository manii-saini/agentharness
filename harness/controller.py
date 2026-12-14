#!/usr/bin/env python3
"""Execution Controller for Agent Harness Lab.

Manages the overall agent execution flow with harness controls.
"""

import logging
import time
from typing import Any, Dict, Optional, List

from models.schemas import AgentExecution, HarnessConfig, ToolResult


class ExecutionController:
    """Controls the execution flow of the AI agent with harness."""

    def __init__(self, harness_config: HarnessConfig = None):
        self.harness_config = harness_config or HarnessConfig()
        self.execution_log: List[Dict] = []
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None

    def start_execution(self) -> None:
        """Start tracking execution time."""
        self.start_time = time.time()
        self.execution_log = []
        logger.info("Execution started")

    def end_execution(self) -> Dict[str, Any]:
        """End execution tracking and return metrics."""
        self.end_time = time.time()
        execution_time = self.end_time - self.start_time if self.start_time else 0

        metrics = {
            "execution_time": execution_time,
            "total_events": len(self.execution_log),
            "log": self.execution_log,
        }

        logger.info(f"Execution ended. Time: {execution_time:.2f}s, Events: {len(self.execution_log)}")
        return metrics

    def should_retry(self, error: str, attempt: int) -> bool:
        """Determine if the agent should retry based on config."""
        max_retries = self.harness_config.max_retries
        if attempt >= max_retries:
            return False
        return True

    def should_continue_iteration(self, iteration: int) -> bool:
        """Determine if another iteration should run."""
        max_iterations = self.harness_config.max_iterations
        if iteration >= max_iterations:
            return False
        return True

    def record_event(self, event: Dict[str, Any]) -> None:
        """Record an execution event."""
        self.execution_log.append({
            "timestamp": time.time(),
            "event": event,
        })

    def check_timeout(self, start_time: float, timeout_seconds: int) -> bool:
        """Check if timeout has been exceeded.
        
        Returns True if timeout exceeded.
        """
        elapsed = time.time() - start_time
        if elapsed > timeout_seconds:
            logger.warning(f"Timeout exceeded: {elapsed:.1f}s > {timeout_seconds}s")
            return True
        return False