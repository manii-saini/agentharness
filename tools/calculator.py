#!/usr/bin/env python3
"""Calculator tool for Agent Harness Lab.

Performs addition, subtraction, multiplication and division.
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class CalculatorError(Exception):
    """Raised when calculator operation is invalid."""
    pass


def calculate(expression: str) -> Dict[str, Any]:
    """
    Perform a calculation from a string expression.

    Supports: addition, subtraction, multiplication, division.
    Expression format: "2 + 3", "10 - 4", "6 * 7", "15 / 3"

    Returns:
        Dict with 'success', 'data', or 'error' keys.
    """
    try:
        expression = expression.strip()

        # Parse simple binary operations: "number operator number"
        parts = expression.split()
        if len(parts) != 3:
            raise CalculatorError(f"Invalid expression format: {expression}")

        left = float(parts[0])
        operator = parts[1]
        right = float(parts[2])

        if operator == '+':
            result = left + right
        elif operator == '-':
            result = left - right
        elif operator == '*':
            result = left * right
        elif operator == '/':
            if right == 0:
                raise CalculatorError("Division by zero is not allowed")
            result = left / right
        else:
            raise CalculatorError(f"Unsupported operator: {operator}")

        return {
            "success": True,
            "data": result,
            "error": None,
        }

    except (ValueError, CalculatorError) as e:
        logger.error(f"Calculator error: {e}")
        return {
            "success": False,
            "data": None,
            "error": str(e),
        }
    except Exception as e:
        logger.error(f"Unexpected calculator error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Unexpected error: {str(e)}",
        }


def validate_expression(expression: str) -> bool:
    """Validate that the expression contains only safe operations."""
    allowed_chars = set("0123456789.+-*/ ")
    return all(c in allowed_chars for c in expression) and len(expression) < 100