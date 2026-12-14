#!/usr/bin/env python3
"""Tests for Agent Harness Lab comparison functionality."""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import shutil
import pathlib

from models.schemas import AgentExecution, HarnessConfig
from agent_harness_lab.database.history import History
from agent_harness_lab.database.db import Database


def test_agent_execution_creation():
    """Test creating AgentExecution objects."""
    exec1 = AgentExecution(
        task="Test task 1",
        mode="without_harness",
        status="completed",
        final_answer="Answer 1",
        total_tool_calls=2,
        successful_tool_calls=2,
        failed_tool_calls=0,
        retry_count=0,
        iterations=1,
    )
    
    exec2 = AgentExecution(
        task="Test task 2",
        mode="with_harness",
        status="failed",
        final_answer=None,
        total_tool_calls=5,
        successful_tool_calls=1,
        failed_tool_calls=4,
        retry_count=3,
        iterations=3,
    )
    
    assert exec1.mode == "without_harness"
    assert exec2.mode == "with_harness"
    assert exec1.status == "completed"
    assert exec2.status == "failed"
    assert exec1.retry_count == 0
    assert exec2.retry_count == 3


def test_execution_history_save_and_retrieve():
    """Test execution history save and retrieve."""
    import os
    db_path = "/tmp/test_history.db"
    # Clean up any existing file
    if os.path.exists(db_path):
        os.remove(db_path)
    
    db = Database(db_path)
    
    execution = AgentExecution(
        task="History test task",
        mode="with_harness",
        status="completed",
        final_answer="History test answer",
    )
    
    # Save
    exec_id = db.save_execution(execution)
    assert exec_id is not None
    
    # Retrieve
    retrieved = db.get_execution(exec_id)
    assert retrieved is not None
    assert retrieved.task == "History test task"
    assert retrieved.status == "completed"
    assert retrieved.final_answer == "History test answer"
    
    # Cleanup
    db.delete_execution(exec_id)
    if os.path.exists(db_path):
        os.remove(db_path)


def test_execution_history_list_recent():
    """Test listing recent executions."""
    import os
    db_path = "/tmp/test_history_list.db"
    # Clean up any existing file
    if os.path.exists(db_path):
        os.remove(db_path)
    
    db = Database(db_path)
    
    # Add a few executions
    for i in range(3):
        exec_data = AgentExecution(
            task=f"List test task {i}",
            mode="with_harness" if i % 2 == 0 else "without_harness",
            status="completed",
            final_answer=f"Answer {i}",
        )
        db.save_execution(exec_data)
    
    # List recent
    recent = db.get_recent_executions(limit=3)
    assert len(recent) == 3
    
    # Cleanup
    if os.path.exists(db_path):
        os.remove(db_path)


def test_comparison_metrics_calculation():
    """Test comparison metrics are calculated from actual data."""
    exec_without = AgentExecution(
        task="Comparison test",
        mode="without_harness",
        status="failed",
        final_answer=None,
        total_tool_calls=1,
        successful_tool_calls=0,
        failed_tool_calls=1,
        retry_count=0,
        iterations=1,
    )
    
    exec_with = AgentExecution(
        task="Comparison test",
        mode="with_harness",
        status="completed",
        final_answer="Success with harness",
        total_tool_calls=2,
        successful_tool_calls=2,
        failed_tool_calls=0,
        retry_count=1,
        iterations=2,
    )
    
    # Verify metrics are correctly set
    assert exec_without.total_tool_calls == 1
    assert exec_with.total_tool_calls == 2
    assert exec_without.successful_tool_calls == 0
    assert exec_with.successful_tool_calls == 2
    assert exec_without.failed_tool_calls == 1
    assert exec_with.failed_tool_calls == 0
    assert exec_without.retry_count == 0
    assert exec_with.retry_count == 1


def test_harness_config_defaults():
    """Test HarnessConfig default values."""
    config = HarnessConfig()
    assert config.max_retries == 3
    assert config.max_iterations == 10
    assert config.tool_timeout == 30
    assert config.human_approval is False
    assert config.logging is True