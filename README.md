# Agent Harness Lab

A web application demonstrating the practical difference between:
1. **AI Agent WITHOUT Agent Harness**
2. **AI Agent WITH Agent Harness**

Built with Python 3.11+, Ollama, LangGraph, Streamlit, Pydantic, SQLite.

## Overview

This project provides a hands-on comparison of AI agent behavior with and without an "agent harness" — a set of supporting components that provide retry logic, state management, error handling, human approval flows, and monitoring.

## Features

| Feature | Without Harness | With Harness |
|---------|----------------|--------------|
| **Retry Logic** | No automatic retries | Configurable max retries |
| **Timeouts** | No tool execution timeouts | Configurable tool timeout (seconds) |
| **State Management** | Basic execution only | Full state persistence and management |
| **Error Handling** | Raw errors exposed | Structured error handling |
| **Human Approval** | Not supported | Pause for confirmation before sensitive actions |
| **Monitoring** | Basic output | Execution tracking and metrics |
| **Failure Recovery** | Fails on first error | Retries according to configuration |

## Project Structure

```
Agent-Harness-Lab/
├── app.py                      # Main Streamlit application
├── PROJECT_SUMMARY.py          # Project structure verification
├── agents/
│   ├── no_harness_agent.py    # Basic agent without harness
│   └── harness_agent.py       # Agent with harness components
├── harness/
│   ├── controller.py          # Execution controller
│   ├── retry_manager.py       # Retry logic
│   ├── state_manager.py       # State persistence
│   ├── error_handler.py       # Error handling
│   ├── approval_manager.py    # Human approval flow
│   └── monitor.py             # Execution monitoring
├── llm/
│   └── ollama_client.py       # Ollama API client
├── database/
│   ├── db.py                  # SQLite database operations
│   └── history.py             # Execution history management
├── models/
│   └── schemas.py             # Pydantic data schemas
├── tools/
│   ├── calculator.py          # Calculator tool
│   ├── wikipedia_search.py    # Wikipedia search tool
│   ├── weather.py             # Weather tool
│   ├── file_writer.py         # File writing tool
│   └── python_utility.py      # Python utility tool
├── utils/
│   └── logger.py              # Logging utility
└── tests/                     # Test suite (36 tests)
```

## Prerequisites

### 1. Install Ollama
- Download from: [https://ollama.com](https://ollama.com)
- Install and start the Ollama service

### 2. Pull a Model
```bash
ollama pull llama3.2:latest
# or your preferred model
```

### 3. Python Dependencies
All required packages are available via pip:
```bash
pip install streamlit langgraph langchain-ollama pydantic requests ollama
```

*Note: The following packages were verified installed in the environment:*
- streamlit 1.68.0
- langgraph 1.3.3
- langchain-ollama 1.2.0
- pydantic 2.14.4
- ollama 0.6.5

## Running the Project

### Single Command

```bash
streamlit run app.py
```

### With Explicit Port

```bash
streamlit run app.py --server.port=8501
```

### Access the Application

Open your browser to: `http://localhost:8501`

## How to Use

### Step 1: Model Configuration
- The sidebar checks Ollama connection automatically
- Select an available model from the dropdown
- If Ollama is not connected, follow the setup instructions

### Step 2: Enter User Task
- Enter a task/instruction for the AI agent
- Example: "Search for Python programming language and prepare a short report."

### Step 3: Run Comparisons
- **RUN WITHOUT HARNESS**: Execute the task with a basic agent
- **RUN WITH HARNESS**: Execute the same task with full harness components

### Step 4: Compare Results
View side-by-side comparison including:
- Task status
- Total tool calls
- Successful/failed tool calls
- Retry count
- Agent iterations
- Execution time

### Step 5: Harness Configuration (when using with harness)
- **Maximum retries**: Number of times to retry failed tool execution (1-10)
- **Maximum iterations**: Maximum agent decision cycles (1-20)
- **Tool timeout**: Maximum time (seconds) for tool execution before timeout (5-60)
- **Human approval**: Pause execution before sensitive actions for confirmation
- **Simulate tool failure**: First tool execution will intentionally fail to demonstrate harness recovery

## Key Components

### Agent Harness Components
- **Controller**: Orchestrates the agent execution flow
- **Retry Manager**: Handles automatic retries on tool failures
- **State Manager**: Persists and manages agent state between iterations
- **Error Handler**: Structures and manages errors during execution
- **Approval Manager**: Pauses for human confirmation on sensitive operations
- **Monitor**: Tracks execution progress and metrics

### Without Harness
- Basic agent that runs tools and returns results
- No retry, no timeout, no state management
- Demonstrates raw agent behavior

### With Harness
- Agent with all harness components active
- Shows how retry logic, state management, and error handling improve reliability

## Database

Execution history is stored in SQLite (`execution_history.db`):
- All execution records are persisted
- History can be reviewed via the "Execution History" section
- Each execution includes: task, mode, status, tool calls, retries, iterations, timestamps

## Testing

The project includes 36 tests. To run them:

```bash
python3 -m pytest tests/ --tb=no -q
```

## Troubleshooting

### Ollama Not Connected
1. Ensure Ollama is installed and running
2. Pull a model: `ollama pull llama3.2:latest`
3. Check that the model appears in the sidebar dropdown

### Common Issues
- If you see `Ollama: ❌ Disconnected`, verify Ollama service is running
- If tests fail, ensure all dependencies are installed
- The database file (`execution_history.db`) may need to be deleted if corrupted

## Learning Outcomes

This project helps demonstrate:
1. How agent harnesses improve reliability through retry logic
2. The importance of state management in multi-step agent workflows
3. How error handling prevents cascading failures
4. The value of human oversight in autonomous agent systems
5. Comparison of agent behaviors with and without supporting infrastructure

---

**Built with**: Streamlit, LangGraph, LangChain-Ollama, Pydantic, SQLite