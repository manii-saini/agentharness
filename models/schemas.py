#!/usr/bin/env python3
"""Pydantic models for Agent Harness Lab."""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime


class ToolResult(BaseModel):
    """Result from tool execution."""
    tool_name: str = Field(..., name="tool_name")
    success: bool = Field(True, name="success")
    data: Any = Field(None, name="data")
    error: Optional[str] = Field(None, name="error")
    execution_time: Optional[float] = Field(None, name="execution_time")

    class Config:
        arbitrary_types_allowed = True


class AgentExecution(BaseModel):
    """Track an agent execution session."""
    id: str = Field(default_factory=lambda: f"exec_{datetime.utcnow().timestamp()}")
    task: str = Field(...)
    mode: str = Field(...)  # "without_harness" or "with_harness"
    status: str = Field("pending", name="status")  # pending, running, completed, failed
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(None)
    final_answer: Optional[str] = Field(None)
    total_tool_calls: int = Field(0, name="total_tool_calls")
    successful_tool_calls: int = Field(0, name="successful_tool_calls")
    failed_tool_calls: int = Field(0, name="failed_tool_calls")
    retry_count: int = Field(0, name="retry_count")
    iterations: int = Field(0, name="iterations")
    timeout: bool = Field(False, name="timeout")
    human_approved: bool = Field(False, name="human_approved")
    logs: List[Dict[str, Any]] = Field(default_factory=list, description="Execution event logs")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task": self.task,
            "mode": self.mode,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "final_answer": self.final_answer,
            "total_tool_calls": self.total_tool_calls,
            "successful_tool_calls": self.successful_tool_calls,
            "failed_tool_calls": self.failed_tool_calls,
            "retry_count": self.retry_count,
            "iterations": self.iterations,
            "timeout": self.timeout,
            "human_approved": self.human_approved,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentExecution":
        obj = cls(
            id=data.get("id", ""),
            task=data.get("task", ""),
            mode=data.get("mode", "without_harness"),
            status=data.get("status", "pending"),
            final_answer=data.get("final_answer"),
            total_tool_calls=data.get("total_tool_calls", 0),
            successful_tool_calls=data.get("successful_tool_calls", 0),
            failed_tool_calls=data.get("failed_tool_calls", 0),
            retry_count=data.get("retry_count", 0),
            iterations=data.get("iterations", 0),
            timeout=data.get("timeout", False),
            human_approved=data.get("human_approved", False),
        )
        if data.get("completed_at"):
            obj.completed_at = datetime.fromisoformat(data["completed_at"])
        return obj


class HarnessConfig(BaseModel):
    """Configuration for the Agent Harness."""
    max_retries: int = Field(3, name="max_retries")
    max_iterations: int = Field(10, name="max_iterations")
    tool_timeout: int = Field(30, name="tool_timeout")  # seconds
    human_approval: bool = Field(False, name="human_approval")
    logging: bool = Field(True, name="logging")
    simulate_tool_failure: bool = Field(False, name="simulate_tool_failure")

    @validator("max_retries")
    def max_retries_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("max_retries must be at least 1")
        return v

    @validator("max_iterations")
    def max_iterations_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("max_iterations must be at least 1")
        return v

    @validator("tool_timeout")
    def tool_timeout_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("tool_timeout must be at least 1")
        return v