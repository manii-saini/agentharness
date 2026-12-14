#!/usr/bin/env python3
"""Tests for Agent Harness Lab tools."""

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.calculator import calculate, validate_expression
from tools.wikipedia_search import search
from tools.weather import get_weather
from tools.file_writer import write_report, list_reports
from tools.python_utility import calculate as py_calculate


def test_calculator_addition():
    """Test calculator addition."""
    result = calculate("2 + 3")
    assert result["success"] is True
    assert result["data"] == 5


def test_calculator_subtraction():
    """Test calculator subtraction."""
    result = calculate("10 - 4")
    assert result["success"] is True
    assert result["data"] == 6


def test_calculator_multiplication():
    """Test calculator multiplication."""
    result = calculate("6 * 7")
    assert result["success"] is True
    assert result["data"] == 42


def test_calculator_division():
    """Test calculator division."""
    result = calculate("15 / 3")
    assert result["success"] is True
    assert result["data"] == 5


def test_calculator_division_by_zero():
    """Test calculator division by zero."""
    result = calculate("10 / 0")
    assert result["success"] is False
    assert "Division by zero" in result["error"]


def test_calculator_invalid():
    """Test calculator invalid input."""
    result = calculate("invalid")
    assert result["success"] is False


def test_calculator_validate_expression():
    """Test expression validation."""
    assert validate_expression("2 + 3") is True
    assert validate_expression("10 * 5") is True
    assert validate_expression("unsafe; rm -rf /") is False


def test_wikipedia_search():
    """Test Wikipedia search."""
    result = search("Python (programming language)")
    assert result["success"] is True
    assert result["data"] is not None
    assert "title" in result["data"]
    assert "summary" in result["data"]


def test_weather_get():
    """Test weather fetch."""
    result = get_weather(37.7749, -122.4194)  # San Francisco
    assert result["success"] is True
    assert result["data"] is not None
    assert "temperature" in result["data"] or "weather_description" in result["data"]


def test_file_writer():
    """Test file writer."""
    result = write_report("Test report content", "test_report.txt")
    assert result["success"] is True
    assert result["data"]["filename"] == "test_report.txt"
    
    # List reports
    list_result = list_reports()
    assert list_result["success"] is True
    assert len(list_result["data"]) > 0


def test_python_utility():
    """Test Python utility calculator."""
    result = py_calculate("2 + 3")
    assert result["success"] is True
    assert result["data"] == 5

    result = py_calculate("10 / 2")
    assert result["success"] is True
    assert result["data"] == 5


def test_python_utility_safe():
    """Test Python utility safe operations."""
    # Should not use eval
    result = py_calculate("__import__('os').system('echo hacks')")
    assert result["success"] is False or "not allowed" in (result.get("error", "").lower())


def test_python_utility_dangerous():
    """Test Python utility blocks dangerous patterns."""
    result = py_calculate("eval('1+1')")
    # Should be blocked
    assert result["success"] is False