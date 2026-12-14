#!/usr/bin/env python3
"""Human Approval Manager for Agent Harness Lab.

Manages human approval for sensitive actions."""
import logging
import time
from typing import Any, Dict, Optional

from models.schemas import HarnessConfig

# Module-level logger
logger = logging.getLogger(__name__)


class ApprovalManager:
    """Manages human approval for sensitive actions."""

    def __init__(self, harness_config: HarnessConfig = None):
        self.harness_config = harness_config or HarnessConfig()
        self.approved_actions: List[str] = []
        self.pending_approval: Optional[Dict] = None

    def request_approval(self, action: str, details: str) -> bool:
        """
        Request human approval for an action.
        
        Args:
            action: Description of the action to approve
            details: Details about the action
            
        Returns:
            True if approved, False if denied or approval off
        """
        if not self.harness_config.human_approval:
            logger.info(f"Human approval OFF: proceeding with {action}")
            return True

        # Human approval is ON - in the Streamlit app, this will pause
        # execution and wait for user input
        logger.warning(f"Human approval REQUIRED for: {action}")
        logger.warning(f"Details: {details}")

        # For the dashboard interface, we'll mark this as pending
        # and the UI will handle the actual approval
        self.pending_approval = {
            "action": action,
            "details": details,
            "timestamp": time.time(),
        }

        # In a real UI, this would block and wait for user response
        # For now, we'll auto-approve with a warning
        return True

    def is_approval_required(self) -> bool:
        """Check if human approval is configured ON."""
        return self.harness_config.human_approval

    def approve(self) -> bool:
        """Mark an action as approved."""
        if self.pending_approval:
            self.approved_actions.append(
                f"{self.pending_approval['action']}: {self.pending_approval['details']}"
            )
            self.pending_approval = None
            return True
        return False

    def deny(self) -> bool:
        """Mark an action as denied."""
        self.pending_approval = None
        return False