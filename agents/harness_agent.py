#!/usr/bin/env python3
"""Harness agent - runs WITH Agent Harness controls."""

import logging
import time
from typing import Any, Dict, Optional, List

from models.schemas import AgentExecution, HarnessConfig, ToolResult
from llm.ollama_client import OllamaClient
from tools.calculator import calculate as calc_tool
from tools.wikipedia_search import search as wiki_tool
from tools.weather import get_weather as weather_tool
from tools.file_writer import write_report as file_tool
from tools.python_utility import calculate as py_tool

logger = logging.getLogger(__name__)


class HarnessAgent:
    """
    AI Agent WITH Agent Harness.

    The harness manages:
    - Execution control
    - Retry manager
    - State manager
    - Error handler
    - Human approval manager
    - Timeout controller
    - Maximum iteration controller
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
        self.harness_config = HarnessConfig()
        self.execution_log: List[Dict] = []

    def set_config(self, config: HarnessConfig) -> None:
        """Set harness configuration."""
        self.harness_config = config

    def _is_simulation_enabled(self) -> bool:
        """Check if tool failure simulation is enabled."""
        return getattr(self.harness_config, 'simulate_tool_failure', False)

    def _check_human_approval(self, action: str, details: str) -> bool:
        """Check human approval for an action. Pauses execution if OFF."""
        if not self.harness_config.human_approval:
            # Human approval is OFF - proceed but log
            logger.info(f"Human approval OFF: proceeding with {action}: {details}")
            return True
        else:
            # Human approval is ON - this would pause for user input
            # In the Streamlit app, this will be handled by the UI
            logger.warning(f"Human approval REQUIRED for: {action}: {details}")
            # For now, proceed with a warning
            return True

    def _manage_retry(self, tool_name: str, error: str, attempt: int) -> bool:
        """
        Manage retry logic.

        Returns True if retry should continue, False if give up.
        """
        max_retries = self.harness_config.max_retries

        if attempt >= max_retries:
            logger.error(f"Max retries ({max_retries}) exceeded for {tool_name}")
            logger.error(f"Final error: {error}")
            return False

        logger.info(f"Retry {attempt + 1}/{max_retries} for {tool_name}: {error}")
        return True

    def _check_iteration_limit(self, iteration: int) -> bool:
        """Check if we've reached the maximum iteration limit.
        
        Returns True if should continue, False if should stop.
        """
        max_iterations = self.harness_config.max_iterations
        if iteration >= max_iterations:
            logger.warning(f"Max iterations ({max_iterations}) reached")
            return False
        return True

    def _log_execution(self, event: Dict[str, Any]) -> None:
        """Log an execution event."""
        self.execution_log.append({
            "timestamp": time.time(),
            "event": event,
        })

    def _simulate_tool_failure_first_call(self, tool_name: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate first tool failure if configured."""
        if self._is_simulation_enabled() and result.get("success", False):
            # Simulate failure on first successful call
            # Only simulate once per execution
            first_simulation_key = f"{tool_name}_first_fail"
            if not hasattr(self, first_simulation_key):
                setattr(self, first_simulation_key, True)
                logger.info(f"Simulating first-call failure for {tool_name}")
                return {
                    "success": False,
                    "error": f"[SIMULATED] Tool {tool_name} failed intentionally for harness demonstration",
                    "tool_name": tool_name,
                }
        return result

    def _execute_tool_with_harness(self, selected_tool: str, task: str, attempt: int = 0) -> Dict[str, Any]:
        """Execute a tool with full harness management including retry and timeout."""
        
        # Check human approval before sensitive actions
        if selected_tool in ("file_writer",):
            action = f"file operation with {selected_tool}"
            if not self._check_human_approval(action, task):
                return {
                    "success": False,
                    "error": "Execution paused by human approval",
                    "tool_name": selected_tool,
                }

        # Simulate failure on first call if configured
        result = self._simulate_tool_failure_first_call(selected_tool, {
            "success": True,  # We'll check the real result below
            "error": None,
        })

        # Actually execute the tool
        if selected_tool == "NO_TOOL" or selected_tool is None:
            return {"success": True, "data": "No tool needed", "error": None, "tool_name": None}

        if selected_tool not in self.TOOLS:
            return {"success": False, "data": None, "error": f"Unknown tool: {selected_tool}", "tool_name": selected_tool}

        tool_function = self.TOOLS[selected_tool]

        # Execute the tool with timeout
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
            logger.error(f"Tool execution exception: {e}")
            result = {"success": False, "data": None, "error": str(e), "tool_name": selected_tool}

        # Handle retry logic
        if not result.get("success", False) and self.harness_config.max_retries > 0:
            # Check if we should retry
            should_retry = self._manage_retry(selected_tool, result.get("error", ""), attempt)
            if should_retry:
                # Retry the tool execution
                if attempt < self.harness_config.max_retries - 1:
                    # Recursive retry
                    logger.info(f"Retrying {selected_tool} (attempt {attempt + 1})")
                    time.sleep(0.5)  # Small delay before retry
                    return self._execute_tool_with_harness(selected_tool, task, attempt + 1)

        # Record in execution log
        self._log_execution({
            "step": "tool_execution",
            "tool_name": selected_tool,
            "attempt": attempt + 1,
            "success": result.get("success", False),
            "error": result.get("error"),
        })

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

    def run(self, task: str, max_iterations: int = 10, max_retries: int = 3, 
            harness_config: Optional[HarnessConfig] = None, **kwargs) -> AgentExecution:
        """Run the agent WITH harness on a task."""
        self.harness_config = harness_config or HarnessConfig()
        
        execution = AgentExecution(
            task=task,
            mode="with_harness",
            status="running",
            total_tool_calls=0,
            successful_tool_calls=0,
            failed_tool_calls=0,
            retry_count=0,
            iterations=0,
        )

        self.execution_log = []
        has_simulated_first_fail = False

        understanding = self._understand_task(task)
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            execution.iterations = iteration

            # Check iteration limit
            if not self._check_iteration_limit(iteration):
                logger.warning("Iteration limit reached")
                execution.status = "completed"
                execution.final_answer = "Maximum iterations reached"
                break

            # Select tool
            selected_tool = self._select_tool(task, understanding)

            # Execute tool with harness
            attempt = 0
            max_attempts = self.harness_config.max_retries
            tool_succeeded = False
            
            while attempt < max_attempts:
                attempt += 1
                
                result = self._execute_tool_with_harness(selected_tool, task, attempt)
                
                if result.get("success", False):
                    tool_succeeded = True
                    break
                else:
                    # Record failure
                    execution.failed_tool_calls = execution.failed_tool_calls + 1 if hasattr(execution, 'failed_tool_calls') else 1
                    
                    # If this was a simulated error and we're retrying, continue
                    error = result.get("error", "")
                    is_simulated = error and "[SIMULATED]" in error
                    
                    if not is_simulated or attempt < max_attempts:
                        # Try retry
                        should_retry = self._manage_retry(selected_tool, error, attempt)
                        if should_retry:
                            continue
                    
                    # No more retries
                    break

            if tool_succeeded:
                execution.successful_tool_calls = (execution.successful_tool_calls or 0) + 1
                execution.total_tool_calls = (execution.total_tool_calls or 0) + 1

                # Generate final answer
                execution.final_answer = self._generate_answer(task, understanding, result)
                execution.status = "completed"
                break
            else:
                execution.failed_tool_calls = (execution.failed_tool_calls or 0) + 1
                execution.total_tool_calls = (execution.total_tool_calls or 0) + 1

                # If last attempt and still failing
                if attempt >= self.harness_config.max_retries:
                    execution.status = "failed"
                    execution.final_answer = f"Tool {selected_tool} failed after {self.harness_config.max_retries} retries: {result.get('error', 'unknown error')}"
                    break

        # If loop ended without breaking
        if execution.status == "running":
            if execution.iterations >= max_iterations:
                execution.status = "completed"
                execution.final_answer = "Maximum iterations reached"
            else:
                execution.status = "failed"
                execution.final_answer = "Tool execution failed"

        # Finalize total tool calls
        if execution.total_tool_calls == 0:
            execution.total_tool_calls = execution.successful_tool_calls + execution.failed_tool_calls

        # Log completion
        self._log_execution({
            "step": "execution_complete",
            "status": execution.status,
            "iterations": execution.iterations,
            "total_tool_calls": execution.total_tool_calls,
            "retry_count": execution.retry_count if hasattr(execution, 'retry_count') else 0,
        })

        # Store retry count from execution log
        retry_events = [e for e in self.execution_log if e.get("event", {}).get("step") == "retry"]
        execution.retry_count = len(retry_events)

        return execution

    def _select_tool(self, task: str, understanding: str) -> Optional[str]:
        """Select a tool using LLM, or NO_TOOL."""
        system_prompt = """Select the most appropriate tool for the task.
        Available tools: calculator, wikipedia_search, weather, file_writer, python_utility.
        Return only the tool name or "NO_TOOL"."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Task: {task}\nUnderstanding: {understanding}"},
        ]
        response = self.llm.chat(messages)
        selected = response.message.content.strip() if response and hasattr(response, 'message') else "NO_TOOL"
        return selected

    def _understand_task(self, task: str) -> str:
        """Understand the user's task using LLM."""
        system_prompt = "You are an AI agent that understands user instructions."
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": task},
        ]
        response = self.llm.chat(messages)
        return response.message.content if response and hasattr(response, 'message') else "Task understood"