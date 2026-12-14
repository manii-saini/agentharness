#!/usr/bin/env python3
"""Monitor for Agent Harness Lab.

Handles logging and monitoring of agent execution."""
import logging
import time
from typing import Any, Dict, Optional

from models.schemas import AgentExecution, HarnessConfig, ToolResult


class Monitor:
    """Handles logging and monitoring of agent execution."""

    def __init__(self, harness_config: HarnessConfig = None, enabled: bool = True):
        self.harness_config = harness_config or HarnessConfig()
        self.enabled = self.harness_config.logging and enabled
        self.execution_log: List[Dict] = []
        self.performance_metrics: Dict[str, Any] = {}

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable monitoring."""
        self.enabled = enabled
        logger.info(f"Monitoring {'enabled' if enabled else 'disabled'}")

    def log_tool_execution(self, tool_name: str, success: bool, error: Optional[str] = None, 
                           execution_time: Optional[float] = None) -> None:
        """Log a tool execution event."""
        if not self.enabled:
            return

        entry = {
            "timestamp": time.time(),
            "tool_name": tool_name,
            "success": success,
        }
        if error:
            entry["error"] = error
        if execution_time is not None:
            entry["execution_time"] = execution_time

        self.execution_log.append(entry)
        status = "SUCCESS" if success else "FAILURE"
        logger.info(f"Monitor: {tool_name} - {status}" + (f" ({error})" if error else ""))

    def log_iteration(self, iteration: int, action: str, details: Optional[str] = None) -> None:
        """Log an iteration event."""
        if not self.enabled:
            return

        entry = {
            "timestamp": time.time(),
            "iteration": iteration,
            "action": action,
        }
        if details:
            entry["details"] = details

        self.execution_log.append(entry)
        logger.info(f"Monitor: Iteration {iteration} - {action}")

    def log_execution_start(self, task: str, mode: str) -> None:
        """Log the start of an execution."""
        if not self.enabled:
            return

        entry = {
            "timestamp": time.time(),
            "event": "execution_start",
            "task": task,
            "mode": mode,
        }
        self.execution_log.append(entry)
        logger.info(f"Monitor: Execution started - Mode: {mode}, Task: {task[:50]}...")

    def log_execution_end(self, execution: AgentExecution) -> None:
        """Log the end of an execution and collect performance metrics."""
        if not self.enabled:
            return

        self.performance_metrics = {
            "execution_time": execution.final_answer is not None or execution.status == "completed",
            "total_tool_calls": execution.total_tool_calls,
            "successful_calls": execution.successful_tool_calls,
            "failed_calls": execution.failed_tool_calls,
            "retry_count": execution.retry_count,
            "iterations": execution.iterations,
            "status": execution.status,
            "mode": execution.mode,
        }

        entry = {
            "timestamp": time.time(),
            "event": "execution_end",
            "metrics": self.performance_metrics,
        }
        self.execution_log.append(entry)

        status_str = execution.status.upper() if execution.status else "UNKNOWN"
        logger.info(f"Monitor: Execution completed - Status: {status_str}, "
                    f"Iterations: {execution.iterations}, "
                    f"Tool calls: {execution.total_tool_calls}")

    def get_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        return self.performance_metrics

    def get_execution_log(self) -> List[Dict]:
        """Get the full execution log."""
        return self.execution_log