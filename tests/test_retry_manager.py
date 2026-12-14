#!/usr/bin/env python3
"""Tests for Agent Harness Lab harness components."""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.schemas import HarnessConfig
from agent_harness_lab.harness.retry_manager import RetryManager
from agent_harness_lab.harness.state_manager import StateManager
from agent_harness_lab.harness.approval_manager import ApprovalManager


def test_retry_manager_initialization():
    """Test retry manager initializes with config."""
    config = HarnessConfig(max_retries=3)
    manager = RetryManager(config)
    assert manager.max_retries == 3


def test_retry_manager_should_retry():
    """Test retry manager should retry logic."""
    config = HarnessConfig(max_retries=3)
    manager = RetryManager(config)
    
    # Should retry within limit
    assert manager.should_retry("error", 0) is True
    assert manager.should_retry("error", 1) is True
    assert manager.should_retry("error", 2) is True
    
    # Should not retry after limit
    assert manager.should_retry("error", 3) is False


def test_retry_manager_get_count():
    """Test retry manager gets correct count."""
    config = HarnessConfig(max_retries=5)
    manager = RetryManager(config)
    
    manager.should_retry("error", 0)
    assert manager.get_retry_count() == 1
    
    manager.should_retry("error", 1)
    assert manager.get_retry_count() == 2


def test_state_manager_initialization():
    """Test state manager initializes."""
    config = HarnessConfig(max_iterations=10)
    manager = StateManager(config)
    
    assert manager.harness_config.max_iterations == 10
    assert manager.should_continue() is True


def test_state_manager_should_continue():
    """Test state manager iteration limit."""
    config = HarnessConfig(max_iterations=3)
    manager = StateManager(config)
    
    # Should continue initially
    assert manager.should_continue() is True
    
    manager.update_iteration(3)
    # Should not continue after limit
    assert manager.should_continue() is False


def test_state_manager_record_result():
    """Test state manager records tool results."""
    config = HarnessConfig()
    manager = StateManager(config)
    
    # Record successful result
    result = type('obj', (object,), {'success': True, 'error': None})()
    manager.record_tool_result(result)
    assert manager.successful_tools == 1
    
    # Record failed result
    result2 = type('obj', (object,), {'success': False, 'error': 'test error'})()
    manager.record_tool_result(result2)
    assert manager.failed_tools == 1
    assert "test error" in manager.error_history


def test_approval_manager_init():
    """Test approval manager initializes."""
    config = HarnessConfig(human_approval=False)
    manager = ApprovalManager(config)
    
    assert manager.is_approval_required() is False


def test_approval_manager_approval_on():
    """Test approval manager with approval ON."""
    config = HarnessConfig(human_approval=True)
    manager = ApprovalManager(config)
    
    assert manager.is_approval_required() is True
    
    # Should still proceed but with warning
    result = manager.request_approval("test action", "test details")
    # In current implementation, auto-approves with warning
    assert result is True


def test_harness_config_validation():
    """Test harness config validation."""
    # Valid config
    config = HarnessConfig(max_retries=3, max_iterations=10, tool_timeout=30)
    assert config.max_retries == 3
    assert config.max_iterations == 10
    assert config.tool_timeout == 30
    
    # Invalid: max_retries too low
    try:
        HarnessConfig(max_retries=0)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    
    # Invalid: max_iterations too low
    try:
        HarnessConfig(max_iterations=0)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass