#!/usr/bin/env python3
"""Database module for Agent Harness Lab.

Handles SQLite database operations for execution history."""
import sqlite3
import json
import logging
from typing import Any, Dict, List, Optional

from models.schemas import AgentExecution

# Setup module-level logger
logger = logging.getLogger(__name__)


class Database:
    """Database handler for execution history using SQLite."""

    def __init__(self, db_path: str = "execution_history.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the database with required tables."""
        conn = self._get_connection()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS executions (
                    id TEXT PRIMARY KEY,
                    task TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    final_answer TEXT,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    total_tool_calls INTEGER DEFAULT 0,
                    successful_tool_calls INTEGER DEFAULT 0,
                    failed_tool_calls INTEGER DEFAULT 0,
                    retry_count INTEGER DEFAULT 0,
                    iterations INTEGER DEFAULT 0,
                    timeout BOOLEAN DEFAULT FALSE,
                    human_approved BOOLEAN DEFAULT FALSE
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS execution_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    event_type TEXT NOT NULL,
                    tool_name TEXT,
                    success INTEGER,
                    error_text TEXT,
                    FOREIGN KEY (execution_id) REFERENCES executions (id)
                )
            """)
            conn.commit()
        finally:
            conn.close()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def save_execution(self, execution: AgentExecution) -> str:
        """Save an execution record to the database."""
        execution_id = execution.id
        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO executions 
                   (id, task, mode, status, final_answer, created_at, completed_at,
                    total_tool_calls, successful_tool_calls, failed_tool_calls,
                    retry_count, iterations, timeout, human_approved)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    execution_id,
                    execution.task,
                    execution.mode,
                    execution.status,
                    execution.final_answer,
                    execution.created_at.isoformat() if execution.created_at else None,
                    execution.completed_at.isoformat() if execution.completed_at else None,
                    execution.total_tool_calls,
                    execution.successful_tool_calls,
                    execution.failed_tool_calls,
                    execution.retry_count,
                    execution.iterations,
                    execution.timeout,
                    execution.human_approved,
                )
            )

            # Save execution log events
            for event in execution.execution_log if hasattr(execution, 'execution_log') else []:
                event_type = event.get("event", "unknown")
                timestamp = event.get("timestamp", time.time())
                tool_name = event.get("tool_name")
                success = 1 if event.get("success", True) else 0
                error_text = event.get("error")

                conn.execute(
                    """INSERT INTO execution_logs 
                       (execution_id, timestamp, event_type, tool_name, success, error_text)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (execution_id, timestamp, event_type, tool_name, success, error_text)
                )

            conn.commit()
            logger.info(f"Saved execution {execution_id} to database")
            return execution_id
        except Exception as e:
            logger.error(f"Failed to save execution: {e}")
            raise
        finally:
            conn.close()

    def get_execution(self, execution_id: str) -> Optional[AgentExecution]:
        """Retrieve an execution record from the database."""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM executions WHERE id = ?", (execution_id,)
            ).fetchone()

            if row is None:
                return None

            execution = AgentExecution.from_dict(dict(row))

            # Load associated logs
            logs_rows = conn.execute(
                "SELECT * FROM execution_logs WHERE execution_id = ? ORDER BY timestamp",
                (execution_id,)
            ).fetchall()

            execution.logs = [dict(log) for log in logs_rows]
            return execution
        except Exception as e:
            logger.error(f"Failed to retrieve execution: {e}")
            return None
        finally:
            conn.close()

    def get_recent_executions(self, limit: int = 10) -> List[AgentExecution]:
        """Get recent executions from the database."""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM executions ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()

            executions = [AgentExecution.from_dict(dict(row)) for row in rows]

            # Load logs for each execution
            for execution in executions:
                logs_rows = conn.execute(
                    "SELECT * FROM execution_logs WHERE execution_id = ? ORDER BY timestamp",
                    (execution.id,)
                ).fetchall()
                execution.logs = [dict(log) for log in logs_rows]

            return executions
        except Exception as e:
            logger.error(f"Failed to retrieve recent executions: {e}")
            return []
        finally:
            conn.close()

    def delete_execution(self, execution_id: str) -> bool:
        """Delete an execution record from the database."""
        conn = self._get_connection()
        try:
            # Delete logs first, then execution
            conn.execute("DELETE FROM execution_logs WHERE execution_id = ?", (execution_id,))
            conn.execute("DELETE FROM executions WHERE id = ?", (execution_id,))
            conn.commit()
            logger.info(f"Deleted execution {execution_id} from database")
            return True
        except Exception as e:
            logger.error(f"Failed to delete execution: {e}")
            return False
        finally:
            conn.close()


class History:
    """High-level interface for execution history management."""

    def __init__(self, db: Database = None):
        self.db = db or Database()

    def save(self, execution: AgentExecution) -> str:
        """Save an execution to history."""
        return self.db.save_execution(execution)

    def retrieve(self, execution_id: str) -> Optional[AgentExecution]:
        """Retrieve an execution from history."""
        return self.db.get_execution(execution_id)

    def list_recent(self, limit: int = 10) -> List[AgentExecution]:
        """List recent executions."""
        return self.db.get_recent_executions(limit)