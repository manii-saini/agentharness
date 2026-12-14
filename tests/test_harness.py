#!/usr/bin/env python3
"""Tests for Agent Harness Lab harness agent."""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.schemas import HarnessConfig
from agent_harness_lab.agents.harness_agent import HarnessAgent
from agent_harness_lab.agents.no_harness_agent import NoHarnessAgent


def test_harness_agent_initialization():
    """Test harness agent initializes."""
    agent = HarnessAgent()
    assert agent is not None


def test_harness_agent_set_config():
    """Test harness agent can set configuration."""
    agent = HarnessAgent()
    config = HarnessConfig(max_retries=3, max_iterations=10)
    agent.set_config(config)
    assert agent.harness_config.max_retries == 3


def test_harness_agent_run_without_task():
    """Test harness agent run without task."""
    agent = HarnessAgent()
    # Should not crash, should return execution with proper structure
    execution = agent.run(task="")
    assert execution is not None
    assert hasattr(execution, "id")


def test_harness_agent_mode():
    """Test harness agent mode is 'with_harness'."""
    agent = HarnessAgent()
    execution = agent.run(task="test task")
    assert execution.mode == "with_harness"


def test_no_harness_agent_mode():
    """Test no-harness agent mode is 'without_harness'."""
    agent = NoHarnessAgent()
    execution = agent.run(task="test task")
    assert execution.mode == "without_harness"


def test_no_harness_agent_successful():
    """Test no-harness agent with calculation task."""
    agent = NoHarnessAgent()
    execution = agent.run(task="2 + 3")
    assert execution.mode == "without_harness"
    # If successful, should have final answer
    if execution.final_answer:
        assert isinstance(execution.final_answer, str)


def test_no_harness_agent_failed():
    """Test no-harness agent with failing task."""
    agent = NoHarnessAgent()
    execution = agent.run(task="nonexistent task")
    assert execution.mode == "without_harness"


def test_agent_execution_schema():
    """Test AgentExecution schema."""
    from models.schemas import AgentExecution
    
    execution = AgentExecution(
        task="test task",
        mode="with_harness",
        status="running",
    )
    assert execution.task == "test task"
    assert execution.mode == "with_harness"
    assert execution.status == "running"
    
    # Test to_dict / from_dict roundtrip
    data = execution.to_dict()
    restored = AgentExecution.from_dict(data)
    assert restored.task == execution.task
    assert restored.mode == execution.mode
    assert restored.status == execution.status


def test_harness_config_roundtrip():
    """Test HarnessConfig roundtrip."""
    from models.schemas import HarnessConfig
    
    config = HarnessConfig(max_retries=3, max_iterations=10, tool_timeout=30, human_approval=True)
    data = config.dict()
    restored = HarnessConfig(**data)
    assert restored.max_retries == config.max_retries
    assert restored.max_iterations == config.max_iterations
    assert restored.tool_timeout == config.tool_timeout
    assert restored.human_approval == config.human_approval