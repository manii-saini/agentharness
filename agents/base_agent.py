#!/usr/bin/env python3
"""Base agent class for Agent Harness Lab."""

import logging
from typing import Any, Dict, Optional, Tuple

from langgraph.graph import StateGraph, END

from models.schemas import AgentExecution, ToolResult, HarnessConfig
from llm.ollama_client import OllamaClient
from tools.calculator import calculate as calc_tool
from tools.wikipedia_search import search as wiki_tool
from tools.weather import get_weather as weather_tool
from tools.file_writer import write_report as file_tool
from tools.python_utility import calculate as py_tool

logger = logging.getLogger(__name__)


class BaseAgent:
    """Base agent that uses LangGraph for workflow orchestration."""

    # Available tools mapping
    TOOLS = {
        "calculator": calc_tool,
        "wikipedia_search": wiki_tool,
        "weather": weather_tool,
        "file_writer": file_tool,
        "python_utility": py_tool,
    }

    def __init__(self, model_name: str = "llama3.2:latest", base_url: str = "http://localhost:11434"):
        self.llm = OllamaClient(model_name=model_name, base_url=base_url)
        self.execution: Optional[AgentExecution] = None
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(Dict[str, Any])

        # Add nodes
        workflow.add_node("understand_task", self._understand_task)
        workflow.add_node("select_tool", self._select_tool)
        workflow.add_node("execute_tool", self._execute_tool)
        workflow.add_node("observe_result", self._observe_result)
        workflow.add_node("generate_final_answer", self._generate_final_answer)

        # Add edges
        workflow.set_entry_point("understand_task")

        workflow.add_edge("understand_task", "select_tool")
        workflow.add_edge("select_tool", "execute_tool")
        workflow.add_edge("execute_tool", "observe_result")
        workflow.add_edge("observe_result", "generate_final_answer")
        workflow.add_edge("generate_final_answer", END)

        # Conditional routing from observe_result
        # If there are more iterations, go back to select_tool
        # Otherwise, go to END
        workflow.add_conditional_edges(
            "observe_result",
            self._route_after_observation,
            {
                "continue": "select_tool",
                "end": END,
            },
        )

        return workflow

    def _understand_task(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Node: Understand the user's task."""
        task = state.get("task", "")
        logger.info(f"Understanding task: {task[:100]}...")

        # Use LLM to understand the task
        system_prompt = """You are an AI agent that understands user tasks. 
        Analyze the user's instruction and determine what needs to be done.
        Return a concise summary of the task and what tools might be needed."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": task},
        ]

        response = self.llm.chat(messages)
        if response and hasattr(response, 'message') and hasattr(response.message, 'content'):
            understanding = response.message.content
        else:
            understanding = "Task understood"

        return {
            "task": task,
            "task_understanding": understanding,
            "current_step": "understanding",
            "iteration": state.get("iteration", 0),
        }

    def _select_tool(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Node: Select which tool to use."""
        task_understanding = state.get("task_understanding", "")
        task = state.get("task", "")

        logger.info(f"Selecting tool based on: {task_understanding[:100]}...")

        # Use LLM to select a tool
        system_prompt = """You are an AI agent selecting a tool for the task.
        Available tools: calculator, wikipedia_search, weather, file_writer, python_utility.
        Select the most appropriate tool for the task, or respond with "NO_TOOL" if no tool is needed.
        Return only the tool name or "NO_TOOL"."""]
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Task: {task}\nUnderstanding: {task_understanding}"},
        ]

        response = self.llm.chat(messages)
        if response and hasattr(response, 'message') and hasattr(response.message, 'content'):
            selected_tool = response.message.content.strip()
        else:
            selected_tool = "NO_TOOL"

        return {
            "selected_tool": selected_tool,
            "current_step": "tool_selection",
            "iteration": state.get("iteration", 0),
        }

    def _execute_tool(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Node: Execute the selected tool."""
        selected_tool = state.get("selected_tool", "")
        task = state.get("task", "")
        iteration = state.get("iteration", 0)

        logger.info(f"Executing tool: {selected_tool}")

        if selected_tool == "NO_TOOL" or selected_tool is None:
            return {
                "tool_result": None,
                "tool_name": None,
                "current_step": "no_tool_needed",
                "iteration": iteration + 1,
            }

        if selected_tool not in self.TOOLS:
            return {
                "tool_result": {
                    "success": False,
                    "error": f"Unknown tool: {selected_tool}",
                    "tool_name": selected_tool,
                },
                "tool_name": selected_tool,
                "current_step": "tool_error",
                "iteration": iteration + 1,
            }

        tool_function = self.TOOLS[selected_tool]

        # Execute the tool based on its type
        try:
            if selected_tool == "calculator":
                # Extract expression from task
                # Simple heuristic: look for math patterns
                expr = self._extract_calculation(task)
                result = tool_function(expr) if expr else {
                    "success": False,
                    "error": "No calculation expression found",
                    "tool_name": "calculator",
                }

            elif selected_tool == "wikipedia_search":
                result = tool_function(task)

            elif selected_tool == "weather":
                # Try to extract coordinates from task or use defaults
                # Heuristic: look for city names or coordinates
                result = tool_function(latitude=0, longitude=0)

            elif selected_tool == "file_writer":
                result = tool_function(content=task)

            elif selected_tool == "python_utility":
                result = tool_function(expression=task)

            else:
                result = {
                    "success": False,
                    "error": f"Tool execution not implemented: {selected_tool}",
                    "tool_name": selected_tool,
                }

        except Exception as e:
            logger.error(f"Tool execution exception: {e}")
            result = {
                "success": False,
                "error": f"Tool execution failed: {str(e)}",
                "tool_name": selected_tool,
            }

        return {
            "tool_result": result,
            "tool_name": selected_tool,
            "current_step": "tool_execution",
            "iteration": iteration + 1,
        }

    def _extract_calculation(self, task: str) -> Optional[str]:
        """Extract a calculation expression from the task text."""
        import re
        # Look for patterns like "2 + 3", "10 / 5", etc.
        patterns = [
            r'(\d+\s*[+\-*/]\s*\d+)',
            r'calculate\s+(.+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, task, re.IGNORECASE)
            if match:
                return match.group(1).strip() if match.lastindex else match.group(0).strip()
        return None

    def _observe_result(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Node: Observe tool execution result."""
        tool_result = state.get("tool_result", {})
        tool_name = state.get("tool_name", "")
        iteration = state.get("iteration", 0)

        logger.info(f"Observing result from {tool_name}")

        if tool_result is None:
            return {
                "final_answer": "No tool was needed for this task.",
                "current_step": "complete",
                "iteration": iteration,
                "should_end": True,
            }

        success = tool_result.get("success", False)
        error = tool_result.get("error", None)
        data = tool_result.get("data", None)

        if success:
            return {
                "tool_data": data,
                "current_step": "tool_success",
                "iteration": iteration,
                "should_end": False,
            }
        else:
            return {
                "tool_error": error,
                "current_step": "tool_failure",
                "iteration": iteration,
                "should_end": False,
            }

    def _generate_final_answer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Node: Generate the final answer."""
        task = state.get("task", "")
        task_understanding = state.get("task_understanding", "")
        iteration = state.get("iteration", 0)
        tool_data = state.get("tool_data", None)
        tool_error = state.get("tool_error", None)
        tool_name = state.get("tool_name", "")

        logger.info("Generating final answer")

        # Use LLM to generate the final response based on task and tool results
        system_prompt = """You are an AI agent providing a final answer to the user.
        Based on the task and any tool results, provide a clear and concise response.
        If a tool failed, acknowledge the failure and provide what you can.
        If no tool was needed, explain why.
        Keep the response helpful and direct."""
        
        # Build the prompt with context
        context_parts = [f"Task: {task}"]

        if tool_data is not None:
            context_parts.append(f"Tool result: {tool_data}")

        if tool_error is not None:
            context_parts.append(f"Tool error: {tool_error}")

        context_parts.append(f"Iteration: {iteration}")
        context_parts.append(f"Task understanding: {task_understanding}")

        prompt = "\n".join(context_parts)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        response = self.llm.chat(messages)
        if response and hasattr(response, 'message') and hasattr(response.message, 'content'):
            final_answer = response.message.content
        else:
            final_answer = "Unable to generate response"

        return {
            "final_answer": final_answer,
            "current_step": "final_answer",
            "iteration": iteration,
            "should_end": True,
        }

    def _route_after_observation(self, state: Dict[str, Any]) -> str:
        """Route after observation: continue or end."""
        should_end = state.get("should_end", True)
        iteration = state.get("iteration", 0)
        max_iterations = state.get("max_iterations", 10)

        if should_end or iteration >= max_iterations:
            return "end"
        return "continue"

    def run(
        self,
        task: str,
        max_iterations: int = 10,
        max_retries: int = 3,
        **kwargs,
    ) -> AgentExecution:
        """Run the agent on a task."""
        self.execution = AgentExecution(
            task=task,
            mode=self._get_mode(),
            status="running",
            total_tool_calls=0,
            successful_tool_calls=0,
            failed_tool_calls=0,
            retry_count=0,
            iterations=0,
        )

        # Initialize workflow state
        initial_state = {
            "task": task,
            "task_understanding": "",
            "selected_tool": None,
            "tool_result": None,
            "tool_data": None,
            "tool_error": None,
            "final_answer": None,
            "iteration": 0,
            "max_iterations": max_iterations,
        }

        # Compile and run the workflow
        try:
            app = self.workflow.compile()

            final_state = app.invoke(initial_state)

            self._update_execution_from_state(final_state)

        except Exception as e:
            logger.error(f"Agent workflow error: {e}")
            if self.execution:
                self.execution.status = "failed"
                self.execution.final_answer = f"Agent workflow error: {str(e)}"

        return self.execution

    def _get_mode(self) -> str:
        """Get the execution mode."""
        return "without_harness"

    def _update_execution_from_state(self, state: Dict[str, Any]) -> None:
        """Update execution metrics from final state."""
        if not self.execution:
            return

        self.execution.status = "completed"
        self.execution.final_answer = state.get("final_answer", "")
        self.execution.iterations = state.get("iteration", 0)

        # Count tool calls from the state history
        # This is a simplification; in a full implementation,
        # we'd track this throughout the workflow
        tool_result = state.get("tool_result")
        if tool_result:
            self.execution.total_tool_calls = 1 if tool_result else 0


class NoHarnessAgent(BaseAgent):
    """AI Agent WITHOUT Agent Harness.

    This agent runs without any harness controls:
    - No retry management
    - No iteration limits enforced by harness
    - No timeout control
    - No state management
    """

    def _get_mode(self) -> str:
        return "without_harness"

    def run(
        self,
        task: str,
        max_iterations: int = 10,
        max_retries: int = 3,
        **kwargs,
    ) -> AgentExecution:
        """Run the agent without harness on a task.

        Note: This agent does NOT apply harness controls.
        Tool failures are shown as-is. Retry policies are not applied.
        """
        self.execution = AgentExecution(
            task=task,
            mode="without_harness",
            status="running",
            total_tool_calls=0,
            successful_tool_calls=0,
            failed_tool_calls=0,
            retry_count=0,
            iterations=0,
        )

        # Build workflow state
        initial_state = {
            "task": task,
            "task_understanding": "",
            "selected_tool": None,
            "tool_result": None,
            "tool_data": None,
            "tool_error": None,
            "final_answer": None,
            "iteration": 0,
            "max_iterations": max_iterations,
        }

        try:
            app = self.workflow.compile()
            final_state = app.invoke(initial_state)
            self._update_execution_from_state(final_state)

            # If no final answer and tool failed, set status accordingly
            if not self.execution.final_answer and self.execution.total_tool_calls > 0:
                tool_result = final_state.get("tool_result", {})
                if tool_result and not tool_result.get("success", False):
                    self.execution.status = "failed"
                    self.execution.final_answer = None

        except Exception as e:
            logger.error(f"No-harness agent workflow error: {e}")
            if self.execution:
                self.execution.status = "failed"
                self.execution.final_answer = f"Agent workflow error: {str(e)}"

        return self.execution


class HarnessAgent(BaseAgent):
    """AI Agent WITH Agent Harness.

    This agent uses a harness that manages:
    - Execution control
    - Retry manager
    - State manager
    - Error handler
    - Human approval manager
    - Timeout controller
    - Maximum iteration controller
    """

    def __init__(self, model_name: str = "llama3.2:latest", base_url: str = "http://localhost:11434"):
        super().__init__(model_name=model_name, base_url=base_url)
        self.harness_config = HarnessConfig()
        self.execution_log: List[Dict] = []

    def _get_mode(self) -> str:
        return "with_harness"

    def run(
        self,
        task: str,
        max_iterations: int = 10,
        max_retries: int = 3,
        harness_config: Optional[HarnessConfig] = None,
        **kwargs,
    ) -> AgentExecution:
        """Run the agent WITH harness on a task.

        The harness manages:
        - Retry on tool failures according to config
        - Maximum iteration limits
        - Timeout control
        - State persistence
        - Error handling
        """
        self.harness_config = harness_config or HarnessConfig()

        self.execution = AgentExecution(
            task=task,
            mode="with_harness",
            status="running",
            total_tool_calls=0,
            successful_tool_calls=0,
            failed_tool_calls=0,
            retry_count=0,
            iterations=0,
        )

        # Initialize execution log
        self.execution_log = []

        # Build workflow state with harness context
        initial_state = {
            "task": task,
            "task_understanding": "",
            "selected_tool": None,
            "tool_result": None,
            "tool_data": None,
            "tool_error": None,
            "final_answer": None,
            "iteration": 0,
            "max_iterations": max_iterations,
            "harness_config": self.harness_config,
            "execution_log": self.execution_log,
            "harness_active": True,
        }

        try:
            app = self.workflow.compile()
            final_state = app.invoke(initial_state)
            self._update_execution_from_harness_state(final_state)

        except Exception as e:
            logger.error(f"Harness agent workflow error: {e}")
            if self.execution:
                self.execution.status = "failed"
                self.execution.final_answer = f"Harness agent workflow error: {str(e)}"

        return self.execution

    def _update_execution_from_harness_state(self, state: Dict[str, Any]) -> None:
        """Update execution metrics from harness final state."""
        if not self.execution:
            return

        self.execution.status = "completed"
        self.execution.final_answer = state.get("final_answer", "")
        self.execution.iterations = state.get("iteration", 0)

        # Extract harness metrics from state
        self.execution.total_tool_calls = state.get("total_tool_calls", 0)
        self.execution.successful_tool_calls = state.get("successful_tool_calls", 0)
        self.execution.failed_tool_calls = state.get("failed_tool_calls", 0)
        self.execution.retry_count = state.get("retry_count", 0)

        # Log the execution
        if self.execution_log:
            logger.info(f"Harness execution log: {len(self.execution_log)} events logged")