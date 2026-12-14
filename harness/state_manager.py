#!/usr/bin/env python3
"""State Manager for Agent Harness Lab.

Manages the state of the agent execution, including tracking iterations,
tool results, and overall execution state."""
import logging
from typing import Any, Dict, Optional

from models.schemas import AgentExecution, HarnessConfig, ToolResult


class StateManager:
    """Manages the state throughout the agent execution lifecycle."""

    def __init__(self, harness_config: HarnessConfig = None):
        self.harness_config = harness_config or HarnessConfig()
        self.current_iteration = 0
        self.tool_results: List[ToolResult] = []
        self.error_history: List[str] = []
        self.successful_tools: int = 0
        self.failed_tools: int = 0

    def update_iteration(self, increment: int = 1) -> None:
        """Update the current iteration count."""
        self.current_iteration += increment

    def record_tool_result(self, result: ToolResult) -> None:
        """Record a tool execution result."""
        self.tool_results.append(result)
        if result.success:
            self.successful_tools += 1
        else:
            self.failed_tools += 1
            self.error_history.append(result.error or "Unknown error")

    def get_state_summary(self) -> Dict[str, Any]:
        """Get a summary of the current execution state."""
        return {
            "current_iteration": self.current_iteration,
            "total_tool_calls": len(self.tool_results),
            "successful_tools": self.successful_tools,
            "failed_tools": self.failed_tools,
            "error_history": self.error_history[-5:],  # Last 5 errors
            "max_iterations": self.harness_config.max_iterations,
            "max_retries": self.harness_config.max_retries,
        }

    def should_continue(self) -> bool:
        """Determine if the execution should continue."""
        if self.current_iteration >= self.harness_config.max_iterations:
            return False
        return True

    def reset(self) -> None:
        """Reset the state for a new execution."""
        self.current_iteration = 0
        self.tool_results = []
        self.error_history = []
        self.successful_tools = 0
        self.failed_tools = 0