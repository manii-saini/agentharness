#!/usr/bin/env python3
"""No-harness agent - runs without Agent Harness controls."""

import logging
from typing import Any, Dict, Optional

from models.schemas import AgentExecution, HarnessConfig
from llm.ollama_client import OllamaClient
from tools.calculator import calculate as calc_tool
from tools.wikipedia_search import search as wiki_tool
from tools.weather import get_weather as weather_tool
from tools.file_writer import write_report as file_tool
from tools.python_utility import calculate as py_tool

logger = logging.getLogger(__name__)


class NoHarnessAgent:
    """
    AI Agent WITHOUT Agent Harness.

    This agent runs without any harness controls:
    - No retry management
    - No iteration limits enforced by harness
    - No timeout control
    - No state management
    - Tool failures are shown as-is
    """

    TOOLS = {
        "calculator": calc_tool,
        "wikipedia_search": wiki_tool,
        "weather": weather_tool,
        "file_writer": file_tool,
        "python_utility": py_tool,
    }

    def __init__(self, model_name: str = "llama3.2:latest", base_url: str = "http://localhost:11434"):
        self.llm = OllamaClient(model_name=model_name, base_url=base_url)

    def _understand_task(self, task: str) -> Dict[str, Any]:
        """Understand the user's task using LLM."""
        system_prompt = "You are an AI agent that understands user instructions."
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": task},
        ]
        response = self.llm.chat(messages)
        understanding = response.message.content if response and hasattr(response, 'message') else "Task understood"
        return understanding

    def _select_tool(self, task: str, understanding: str) -> Optional[str]:
        """Select a tool using LLM, or NO_TOOL."""
        system_prompt = """Select the most appropriate tool for the task.
        Available: calculator, wikipedia_search, weather, file_writer, python_utility.
        Return only the tool name or "NO_TOOL"."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Task: {task}\nUnderstanding: {understanding}"},
        ]
        response = self.llm.chat(messages)
        selected = response.message.content.strip() if response and hasattr(response, 'message') else "NO_TOOL"
        return selected

    def _execute_tool(self, selected_tool: str, task: str) -> Dict[str, Any]:
        """Execute a tool and return result. No retry, no harness."""
        if selected_tool == "NO_TOOL" or selected_tool is None:
            return {"success": True, "data": "No tool needed", "error": None, "tool_name": None}

        if selected_tool not in self.TOOLS:
            return {"success": False, "data": None, "error": f"Unknown tool: {selected_tool}", "tool_name": selected_tool}

        tool_function = self.TOOLS[selected_tool]

        try:
            if selected_tool == "calculator":
                expr = self._extract_calculation(task)
                result = tool_function(expr) if expr else {"success": False, "error": "No expression found", "tool_name": "calculator"}
            elif selected_tool == "wikipedia_search":
                result = wiki_tool(task)
            elif selected_tool == "weather":
                result = weather_tool(latitude=0, longitude=0)
            elif selected_tool == "file_writer":
                result = file_tool(content=task)
            elif selected_tool == "python_utility":
                result = py_tool(expression=task)
            else:
                result = {"success": False, "error": f"Tool not implemented: {selected_tool}", "tool_name": selected_tool}
        except Exception as e:
            logger.error(f"Tool execution error: {e}")
            result = {"success": False, "data": None, "error": str(e), "tool_name": selected_tool}

        return result

    def _extract_calculation(self, task: str) -> Optional[str]:
        """Extract calculation expression from task."""
        import re
        patterns = [r'(\d+\s*[+\-*/]\s*\d+)', r'calculate\s+(.+)']
        for pattern in patterns:
            match = re.search(pattern, task, re.IGNORECASE)
            if match:
                return match.group(1).strip() if match.lastindex else match.group(0).strip()
        return None

    def _generate_answer(self, task: str, understanding: str, tool_result: Dict[str, Any]) -> str:
        """Generate final answer using LLM."""
        system_prompt = "Provide a final answer based on the task and tool results."
        tr_data = tool_result.get("data", "")
        tr_error = tool_result.get("error", "")
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Task: {task}\nUnderstanding: {understanding}\nTool result: {tr_data}\nTool error: {tr_error}"},
        ]
        response = self.llm.chat(messages)
        return response.message.content if response and hasattr(response, 'message') else "Unable to generate response"

    def run(self, task: str, max_iterations: int = 10, max_retries: int = 3, **kwargs) -> AgentExecution:
        """Run the agent without harness on a task."""
        execution = AgentExecution(
            task=task,
            mode="without_harness",
            status="running",
            total_tool_calls=0,
            successful_tool_calls=0,
            failed_tool_calls=0,
            retry_count=0,
            iterations=0,
        )

        understanding = self._understand_task(task)
        selected_tool = self._select_tool(task, understanding)
        tool_result = self._execute_tool(selected_tool, task)
        execution.total_tool_calls = 1 if selected_tool and selected_tool != "NO_TOOL" else 0
        execution.successful_tool_calls = 1 if tool_result.get("success") else 0
        execution.failed_tool_calls = 0 if tool_result.get("success") else 1
        
        if not tool_result.get("success"):
            execution.status = "failed"
            execution.final_answer = None
        else:
            execution.final_answer = self._generate_answer(task, understanding, tool_result)
            execution.status = "completed"
            execution.iterations = 1

        return execution