#!/usr/bin/env python3
"""Execution History module for Agent Harness Lab.

Provides interface for reviewing previous executions."""
import json
from typing import Any, Dict, List, Optional

from database.db import Database as DbHistory
from models.schemas import AgentExecution


class History:
    """Manages execution history and reviews."""

    def __init__(self, db_path: str = "execution_history.db"):
        self.db = DbHistory(db_path)

    def save_execution(self, execution: AgentExecution) -> str:
        """Save an execution to history."""
        return self.db.save_execution(execution)

    def get_execution(self, execution_id: str) -> Optional[AgentExecution]:
        """Get a specific execution by ID."""
        return self.db.get_execution(execution_id)

    def list_recent(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get a list of recent executions with summary metrics."""
        executions = self.db.get_recent_executions(limit)
        
        summaries = []
        for exec_data in executions:
            summaries.append({
                "id": exec_data.id,
                "task": exec_data.task[:80] + "..." if len(exec_data.task) > 80 else exec_data.task,
                "mode": exec_data.mode,
                "status": exec_data.status,
                "final_answer": exec_data.final_answer[:80] + "..." if exec_data.final_answer and len(exec_data.final_answer) > 80 else exec_data.final_answer,
                "created_at": exec_data.created_at.isoformat() if exec_data.created_at else None,
                "total_tool_calls": exec_data.total_tool_calls,
                "successful_tool_calls": exec_data.successful_tool_calls,
                "failed_tool_calls": exec_data.failed_tool_calls,
                "retry_count": exec_data.retry_count,
                "iterations": exec_data.iterations,
            })
        
        return summaries

    def compare_executions(self, exec_id1: str, exec_id2: str) -> Dict[str, Any]:
        """Compare two executions and return metrics differences."""
        exec1 = self.db.get_execution(exec_id1)
        exec2 = self.db.get_execution(exec_id2)
        
        if not exec1 or not exec2:
            raise ValueError("One or both executions not found")
        
        return {
            "execution_1": {
                "id": exec1.id,
                "mode": exec1.mode,
                "status": exec1.status,
                "task": exec1.task,
                "total_tool_calls": exec1.total_tool_calls,
                "successful_tool_calls": exec1.successful_tool_calls,
                "failed_tool_calls": exec1.failed_tool_calls,
                "retry_count": exec1.retry_count,
                "iterations": exec1.iterations,
                "execution_time_estimate": self._estimate_time(exec1),
            },
            "execution_2": {
                "id": exec2.id,
                "mode": exec2.mode,
                "status": exec2.status,
                "task": exec2.task,
                "total_tool_calls": exec2.total_tool_calls,
                "successful_tool_calls": exec2.successful_tool_calls,
                "failed_tool_calls": exec2.failed_tool_calls,
                "retry_count": exec2.retry_count,
                "iterations": exec2.iterations,
                "execution_time_estimate": self._estimate_time(exec2),
            },
            "comparison": {
                "tool_calls_diff": exec2.total_tool_calls - exec1.total_tool_calls,
                "retries_diff": exec2.retry_count - exec1.retry_count,
                "iterations_diff": exec2.iterations - exec1.iterations,
                "status_diff": f"{exec2.status} vs {exec1.status}",
            }
        }

    def _estimate_time(self, execution: AgentExecution) -> str:
        """Estimate execution time based on metrics."""
        # Simple estimation based on tool calls and retries
        base_time = 2.0  # seconds base
        call_time = execution.total_tool_calls * 1.5
        retry_time = execution.retry_count * 1.0
        total = base_time + call_time + retry_time
        return f"{total:.1f}s"