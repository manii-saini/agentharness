#!/usr/bin/env python3
"""Python Utility tool for Agent Harness Lab.

Runs a restricted set of safe mathematical operations.
Does NOT use eval or execute arbitrary user-supplied Python code.
"""

import logging
import re
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class PythonUtilityError(Exception):
    """Raised when Python utility operation is invalid."""
    pass


# Allowed functions
ALLOWED_FUNCTIONS = {
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
    "pow": pow,
    "sqrt": __import__("math").sqrt,
    "sin": __import__("math").sin,
    "cos": __import__("math").cos,
    "tan": __import__("math").tan,
}

# Simple operator check - no regex needed
VALID_CHARACTERS = set("0123456789.+-*/() " + "".join(f"{i}" for i in range(10)))


def calculate(expression: str) -> Dict[str, Any]:
    """
    Calculate a mathematical expression safely.

    Only allows:
    - Numbers and basic operators: + - * / ( )
    - Allowed math functions: abs, min, max, round, pow, sqrt, sin, cos, tan
    - No arbitrary code execution

    Args:
        expression: The mathematical expression to evaluate.

    Returns:
        Dict with 'success', 'data', or 'error' keys.
    """
    try:
        if not expression or not expression.strip():
            raise PythonUtilityError("Expression is empty")

        if len(expression) > 200:
            raise PythonUtilityError("Expression too long")

        expr = expression.strip()

        # Check for dangerous keywords/patterns using simple string checks
        dangerous_keywords = [
            "eval", "__import__", "open(", "import ", "exec ",
            "__", "subprocess", "os.system", "os.popen"
        ]
        
        expr_lower = expr.lower()
        for kw in dangerous_keywords:
            if kw.lower() in expr_lower:
                raise PythonUtilityError(
                    f"Dangerous pattern detected: '{kw}'"
                )

        # Check characters: only allow digits, operators, spaces, and function names
        allowed_chars = set("0123456789.+-*/() abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ., ")
        if not all(c in allowed_chars or c.isspace() for c in expr):
            raise PythonUtilityError(
                "Expression contains disallowed characters"
            )

        # Parse and evaluate using ast module
        import ast
        import operator as op

        # Supported operators
        _operators = {
            ast.Add: op.add,
            ast.Sub: op.sub,
            ast.Mult: op.mul,
            ast.Div: op.truediv,
            ast.USub: op.neg,
            ast.UAdd: op.pos,
        }

        def _eval_node(node):
            if isinstance(node, ast.Constant):
                if isinstance(node.value, (int, float)):
                    return node.value
                raise PythonUtilityError("Non-numeric constant")
            elif isinstance(node, ast.BinOp):
                left = _eval_node(node.left)
                right = _eval_node(node.right)
                return _operators[type(node.op)](left, right)
            elif isinstance(node, ast.UnaryOp):
                operand = _eval_node(node.operand)
                return _operators[type(node.op)](operand)
            elif isinstance(node, ast.Call):
                # Function call
                func = node.func
                if isinstance(func, ast.Name):
                    fname = func.id
                    if fname in ALLOWED_FUNCTIONS:
                        args = [_eval_node(arg) for arg in node.args]
                        return ALLOWED_FUNCTIONS[fname](*args)
                    raise PythonUtilityError(f"Function '{fname}' not allowed")
                raise PythonUtilityError(f"Function name '{func.id}' not allowed")
            elif isinstance(node, ast.Name):
                raise PythonUtilityError(f"Variable '{node.id}' not allowed")
            else:
                raise PythonUtilityError(f"Unsupported expression element: {type(node)}")

        try:
            tree = ast.parse(expr, mode="eval")
            result = _eval_node(tree.body)
            return {
                "success": True,
                "data": result,
                "error": None,
            }
        except SyntaxError as e:
            raise PythonUtilityError(f"Invalid syntax: {e}")

    except (PythonUtilityError, ValueError) as e:
        logger.error(f"Python utility error: {e}")
        return {
            "success": False,
            "data": None,
            "error": str(e),
        }
    except Exception as e:
        logger.error(f"Unexpected Python utility error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Unexpected error: {str(e)}",
        }