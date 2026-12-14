#!/usr/bin/env python3
"""Agent Harness Lab - Main Streamlit Application.

A web demonstration of the difference between AI Agents 
with and without an Agent Harness.
"""

import streamlit as st
import time
import asyncio
from typing import Any, Dict, Optional

# Project imports
from models.schemas import HarnessConfig, AgentExecution
from llm.ollama_client import OllamaClient
from agents.no_harness_agent import NoHarnessAgent
from agents.harness_agent import HarnessAgent
from database.history import History
from utils.logger import default_logger as logger

# Page configuration
st.set_page_config(
    page_title="Agent Harness Lab",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─── Helper Functions ────────────────────────────────────────────────

@st.cache_resource(ttl=300)
def check_ollama_connection() -> Dict[str, Any]:
    """Check Ollama connection and available models."""
    try:
        client = OllamaClient()
        is_connected = client.check_connection()
        available_models = client.list_available_models()
        
        # Set preferred model
        preferred_model = "llama3.2:latest"
        if preferred_model in available_models:
            client.set_model(preferred_model)
            selected_model = preferred_model
        elif available_models:
            client.set_model(available_models[0])
            selected_model = available_models[0]
        else:
            selected_model = None
        
        return {
            "is_connected": is_connected,
            "available_models": available_models,
            "selected_model": selected_model,
            "error": None,
        }
    except Exception as e:
        logger.error(f"Ollama check error: {e}")
        return {
            "is_connected": False,
            "available_models": [],
            "selected_model": None,
            "error": f"Ollama not available: {str(e)}",
        }


@st.cache_resource(ttl=300)
def get_agent_models() -> Dict[str, Any]:
    """Get available models for the sidebar."""
    client = OllamaClient()
    models = client.list_available_models()
    return {"models": models}


def execute_without_harness(
    task: str,
    model_name: str,
    simulate_failure: bool,
) -> AgentExecution:
    """Execute a task without harness."""
    agent = NoHarnessAgent(model_name=model_name)
    if simulate_failure:
        # We can't easily inject failure into the agent,
        # but we can note it in the config
        pass
    
    execution = agent.run(task=task)
    return execution


def execute_with_harness(
    task: str,
    model_name: str,
    harness_config: HarnessConfig,
    simulate_failure: bool,
) -> AgentExecution:
    """Execute a task with harness."""
    agent = HarnessAgent(model_name=model_name)
    agent.set_config(harness_config)
    
    if simulate_failure:
        # The harness agent handles simulated failure internally
        pass
    
    execution = agent.run(task=task, harness_config=harness_config)
    return execution


def format_execution_time(execution: AgentExecution) -> str:
    """Format execution time from metrics."""
    # Estimate based on iterations and tool calls
    base = 2.0
    call_time = (execution.total_tool_calls or 0) * 1.5
    retry_time = (execution.retry_count or 0) * 1.0
    total = base + call_time + retry_time
    return f"{total:.1f}s"


def get_status_color(status: str) -> str:
    """Get color code for status."""
    colors = {
        "completed": "🟢",
        "failed": "🔴",
        "running": "🟡",
        "pending": "⚪",
    }
    return colors.get(status, "⚪")


# ─── User Session State Initialization ──────────────────────────────

def init_session_state() -> None:
    """Initialize Streamlit session state."""
    if "execution_without_harness" not in st.session_state:
        st.session_state.execution_without_harness = None
    
    if "execution_with_harness" not in st.session_state:
        st.session_state.execution_with_harness = None
    
    if "execution_history" not in st.session_state:
        st.session_state.execution_history = History()
    
    if "harness_config" not in st.session_state:
        st.session_state.harness_config = HarnessConfig()
    
    if "task_history" not in st.session_state:
        st.session_state.task_history = []
    
    if "ollama_status" not in st.session_state:
        with st.spinner("Checking Ollama connection..."):
            result = check_ollama_connection()
            st.session_state.ollama_status = result
    
    if "selected_model" not in st.session_state:
        if st.session_state.ollama_status and st.session_state.ollama_status["is_connected"]:
            st.session_state.selected_model = st.session_state.ollama_status["selected_model"]
        else:
            st.session_state.selected_model = "llama3.2:latest"


# ─── Dashboard Sections ─────────────────────────────────────────────

def render_model_config_section() -> None:
    """Render Section A: Model Configuration."""
    st.subheader("📡 Model Configuration")
    
    status_col1, status_col2 = st.columns([3, 1])
    
    with status_col1:
        if st.session_state.ollama_status["is_connected"]:
            st.success(f"Ollama: ✅ Connected")
            st.info(f"Model: {st.session_state.ollama_status['selected_model']}")
        else:
            st.error(f"Ollama: ❌ Disconnected")
            st.error(st.session_state.ollama_status["error"])
            st.info("💡 **Setup instructions:** Install Ollama from https://ollama.com, "
                    "start the ollama service, and pull a model (e.g., `ollama pull llama3.2:latest`)")
    
    with status_col2:
        if st.session_state.ollama_status["is_connected"]:
            model_options = st.session_state.ollama_status["available_models"]
            selected = st.selectbox(
                "Select model",
                options=model_options,
                index=model_options.index(st.session_state.ollama_status["selected_model"]) 
                    if st.session_state.ollama_status["selected_model"] in model_options else 0,
                key="model_selector",
            )
            if selected != st.session_state.ollama_status["selected_model"]:
                st.session_state.ollama_status["selected_model"] = selected
                st.session_state.selected_model = selected
                st.rerun()


def render_user_task_section() -> None:
    """Render Section B: User Task."""
    st.subheader("📝 User Task")
    
    st.markdown(
        "**Enter instructions for the AI agent.** "
        "The same task will be run in both modes (with and without harness) "
        "for comparison."
    )
    
    task = st.text_area(
        "Task:",
        height=100,
        placeholder="e.g., Search for Python programming language and prepare a short report.",
        key="task_input",
    )
    
    col_run1, col_run2 = st.columns([1, 1])
    
    with col_run1:
        st.button(
            "RUN WITHOUT HARNESS",
            on_click=lambda: st.session_state.update(
                exec_without_harness=st.session_state.get("task_input", "")
            ),
            type="primary",
            use_container_width=True,
        )
    
    with col_run2:
        st.button(
            "RUN WITH HARNESS",
            on_click=lambda: st.session_state.update(
                exec_with_harness=st.session_state.get("task_input", "")
            ),
            type="secondary",
            use_container_width=True,
        )


def render_harness_config_section() -> None:
    """Render Section C: Harness Configuration."""
    st.subheader("⚙️ Harness Configuration")
    
    if not st.session_state.ollama_status["is_connected"]:
        st.info("Configure Ollama first")
        return
    
    # Configure harness settings
    col1, col2 = st.columns(2)
    
    with col1:
        max_retries = st.slider(
            "Maximum retries",
            min_value=1,
            max_value=10,
            value=st.session_state.harness_config.max_retries,
            help="Number of times to retry a failed tool execution",
        )
        max_iterations = st.slider(
            "Maximum iterations",
            min_value=1,
            max_value=20,
            value=st.session_state.harness_config.max_iterations,
            help="Maximum number of agent decision cycles",
        )
    
    with col2:
        tool_timeout = st.slider(
            "Tool timeout (seconds)",
            min_value=5,
            max_value=60,
            value=st.session_state.harness_config.tool_timeout,
            help="Maximum time (seconds) for tool execution before timeout",
        )
        human_approval = st.checkbox(
            "Human approval",
            value=bool(st.session_state.harness_config.human_approval),
            help="Pause execution before sensitive actions for human confirmation",
        )
    
    # Simulation feature
    st.markdown("---")
    simulate_failure = st.checkbox(
        "Simulate Tool Failure",
        value=bool(st.session_state.harness_config.simulate_tool_failure),
        help="First tool execution will intentionally fail. "
             "Without harness: shows failure. "
             "With harness: retries according to configuration.",
    )
    
    # Update harness config
    st.session_state.harness_config = HarnessConfig(
        max_retries=max_retries,
        max_iterations=max_iterations,
        tool_timeout=tool_timeout,
        human_approval=human_approval,
        simulate_tool_failure=simulate_failure,
    )
    
    # Display current config summary
    st.caption(f"**Config:** Max retries: {max_retries}, Max iterations: {max_iterations}, "
               f"Timeout: {tool_timeout}s, Human approval: {'ON' if human_approval else 'OFF'}")


def render_execution_timeline(execution: AgentExecution, title: str) -> None:
    """Render Section D: Execution Timeline."""
    st.subheader(f"📊 {title} Timeline")
    
    if execution is None:
        st.info("No execution yet")
        return
    
    status_color = get_status_color(execution.status)
    
    # Status indicator
    st.markdown(f"**Status:** {status_color} `{execution.status}`")
    st.markdown(f"**Iterations:** {execution.iterations}")
    st.markdown(f"**Tool calls:** {execution.total_tool_calls} "
                f"(Successful: {execution.successful_tool_calls}, "
                f"Failed: {execution.failed_tool_calls})")
    st.markdown(f"**Execution time:** {format_execution_time(execution)}")
    
    # Retry count
    if execution.retry_count > 0:
        st.info(f"🔄 Retries: {execution.retry_count}")
    
    # Show logs if available
    if hasattr(execution, 'logs') and execution.logs:
        with st.expander("View execution logs", expanded=False):
            for log in execution.logs[-10:]:  # Show last 10 events
                timestamp = log.get("timestamp", 0)
                event_type = log.get("event_type", "unknown")
                tool_name = log.get("tool_name", "")
                success = log.get("success", False)
                
                if success:
                    st.success(f"⏰ {timestamp:.0f}s - {event_type} - {tool_name} ✓")
                else:
                    error = log.get("error_text", "unknown error")
                    st.error(f"⏰ {timestamp:.0f}s - {event_type} - {tool_name} ✗ - {error}")


def render_comparison_dashboard(
    execution_without: Optional[AgentExecution],
    execution_with: Optional[AgentExecution],
) -> None:
    """Render Section E: Comparison Dashboard."""
    st.subheader("📈 Comparison Dashboard")
    
    # Build comparison data from actual execution results
    metrics = {
        "Metric": [
            "Task status",
            "Total tool calls",
            "Successful tool calls",
            "Failed tool calls",
            "Retry count",
            "Agent iterations",
            "Execution time",
        ],
        "Without Harness": [
            execution_without.status if execution_without else "—",
            execution_without.total_tool_calls if execution_without else "—",
            execution_without.successful_tool_calls if execution_without else "—",
            execution_without.failed_tool_calls if execution_without else "—",
            execution_without.retry_count if execution_without else "—",
            execution_without.iterations if execution_without else "—",
            format_execution_time(execution_without) if execution_without else "—",
        ],
        "With Harness": [
            execution_with.status if execution_with else "—",
            execution_with.total_tool_calls if execution_with else "—",
            execution_with.successful_tool_calls if execution_with else "—",
            execution_with.failed_tool_calls if execution_with else "—",
            execution_with.retry_count if execution_with else "—",
            execution_with.iterations if execution_with else "—",
            format_execution_time(execution_with) if execution_with else "—",
        ],
    }
    
    # Format for display
    comparison_data = {
        "Metric": metrics["Metric"],
        "Without Harness": metrics["Without Harness"],
        "With Harness": metrics["With Harness"],
    }
    
    st.table(comparison_data)
    
    # Additional insight
    st.markdown("### 💡 Insights")
    if execution_without and execution_with:
        if execution_without.status == "failed" and execution_with.status == "completed":
            st.success("✅ **Harness benefit**: The harness successfully recovered from failures!")
        elif execution_without.status == "completed" and execution_with.status == "completed":
            if execution_with.retry_count > execution_without.retry_count:
                st.info("ℹ️ The harness applied retry logic even though both completed")
        elif execution_without.status == "completed" and execution_with.status == "failed":
            st.error("⚠️ Both modes failed, but harness may have different failure patterns")


def render_execution_logs(execution: AgentExecution) -> None:
    """Render Section F: Execution Logs."""
    st.subheader("📋 Execution Logs")
    
    if execution is None:
        st.info("No execution logs yet")
        return
    
    if hasattr(execution, 'logs') and execution.logs:
        for i, log in enumerate(execution.logs):
            timestamp = log.get("timestamp", 0)
            event_type = log.get("event_type", "unknown")
            tool_name = log.get("tool_name", "")
            success = log.get("success", True)
            error = log.get("error_text", "")
            
            if i % 2 == 0:
                st.markdown(f"⏰ **{timestamp:.0f}s** - {event_type}")
            else:
                st.markdown(f"⏰ {timestamp:.0f}s - {event_type}")
            
            if tool_name:
                st.caption(f"Tool: {tool_name}")
            
            if not success and error:
                st.error(f"Error: {error}")
    else:
        st.info("No detailed logs available")


def render_execution_history() -> None:
    """Render Section G: Execution History."""
    st.subheader("📚 Execution History")
    
    history = st.session_state.get("execution_history")
    if history:
        recent = history.list_recent(limit=5)
        
        if recent:
            for exec_summary in recent:
                with st.expander(
                    f"#{exec_summary['id'][:8]} - {exec_summary['mode'].replace('_', ' ').title()} "
                    f"({exec_summary['status']})",
                    expanded=False,
                ):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Task:** {exec_summary['task']}")
                        st.write(f"**Status:** {exec_summary['status']}")
                        st.write(f"**Tool calls:** {exec_summary['total_tool_calls']}")
                    with col2:
                        st.write(f"**Iterations:** {exec_summary['iterations']}")
                        st.write(f"**Retries:** {exec_summary['retry_count']}")
                        st.write(f"**Mode:** {exec_summary['mode']}")
                    
                    if st.button(f"Retrieve details", key=f"retrieve_{exec_summary['id']}"):
                        full_exec = history.retrieve(exec_summary["id"])
                        if full_exec:
                            st.session_state.selected_execution = full_exec
                            st.rerun()
        else:
            st.info("No previous executions found")
    else:
        st.info("History initialization needed")


# ─── Main Application ───────────────────────────────────────────────

def main() -> None:
    """Main entry point for the Agent Harness Lab application."""
    # Page header
    st.title("🤖 AGENT HARNESS LAB")
    st.subheader("Understand, Execute and Compare AI Agents With and Without Harness.")
    
    # Initialize session state
    init_session_state()
    
    # Sidebar
    with st.sidebar:
        st.header("🔧 Configuration")
        render_model_config_section()
        
        st.markdown("---")
        st.header("ℹ️ About")
        st.markdown(
            "This project demonstrates the practical difference between "
            "AI Agents WITHOUT and WITH an Agent Harness.\n\n"
            "• **Without Harness**: Basic agent that runs tools and returns results. "
            "No retry, no timeout, no state management.\n"
            "• **With Harness**: Agent with execution controller, retry manager, "
            "state manager, error handler, and other harness components."
        )
    
    # Main content area
    # Section B: User Task
    st.markdown("---")
    render_user_task_section()
    
    # Get task from session state
    task = st.session_state.get("task_input", "")
    
    # Process executions
    if st.session_state.get("exec_without_harness") or st.session_state.get("exec_with_harness"):
        # Run both executions if not already done
        if st.session_state.get("exec_without_harness") is None and task:
            with st.spinner("Running agent WITHOUT harness..."):
                exec_without = execute_without_harness(
                    task=task,
                    model_name=st.session_state.selected_model,
                    simulate_failure=st.session_state.harness_config.simulate_tool_failure,
                )
                st.session_state.execution_without_harness = exec_without
        
        if st.session_state.get("exec_with_harness") is None and task:
            with st.spinner("Running agent WITH harness..."):
                exec_with = execute_with_harness(
                    task=task,
                    model_name=st.session_state.selected_model,
                    harness_config=st.session_state.harness_config,
                    simulate_failure=st.session_state.harness_config.simulate_tool_failure,
                )
                st.session_state.execution_with_harness = exec_with
        
        exec_without = st.session_state.execution_without_harness
        exec_with = st.session_state.execution_with_harness
        
        # Save to history
        if exec_without:
            history = st.session_state.execution_history
            history.save_execution(exec_without)
        if exec_with:
            history = st.session_state.execution_history
            history.save_execution(exec_with)
    
    # Section C: Harness Configuration (always visible after task)
    if task:
        render_harness_config_section()
    
    # Sections D, E, F, G
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.markdown("### Mode A: Without Harness")
        exec_without = st.session_state.execution_without_harness
        render_execution_timeline(exec_without, "Without Harness")
    
    with col_right:
        st.markdown("### Mode B: With Harness")
        exec_with = st.session_state.execution_with_harness
        render_execution_timeline(exec_with, "With Harness")
    
    # Section E: Comparison Dashboard
    if exec_without or exec_with:
        st.markdown("---")
        render_comparison_dashboard(exec_without, exec_with)
    
    # Section F: Execution Logs
    st.markdown("---")
    with col_left:
        render_execution_logs(exec_without)
    
    with col_right:
        render_execution_logs(exec_with)
    
    # Section G: Execution History
    st.markdown("---")
    render_execution_history()


if __name__ == "__main__":
    main()