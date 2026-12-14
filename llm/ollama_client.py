#!/usr/bin/env python3
"""Ollama LLM client for Agent Harness Lab."""

import os
import json
import time
import logging
from typing import Any, Dict, List, Optional, Tuple

import ollama

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for interacting with local Ollama LLM."""

    def __init__(
        self,
        model_name: str = "llama3.2:latest",
        base_url: str = "http://localhost:11434",
    ):
        self.model_name = model_name
        self.base_url = base_url
        self._client = ollama.Client(host=base_url)
        self._initialized = False

    def check_connection(self) -> bool:
        """Check if Ollama is running and accessible."""
        try:
            models = ollama.list()
            self._initialized = True
            return True
        except ConnectionError as e:
            logger.warning(f"Ollama connection failed: {e}")
            self._initialized = False
            return False
        except Exception as e:
            logger.warning(f"Ollama unexpected error: {e}")
            self._initialized = False
            return False

    def list_available_models(self) -> List[str]:
        """List available models in Ollama."""
        try:
            models_response = ollama.list()
            model_names = []
            if models_response and models_response.models:
                for model in models_response.models:
                    model_names.append(model.model)
            return model_names
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []

    def set_model(self, model_name: str) -> bool:
        """Set the model to use."""
        try:
            # Verify the model exists or can be used
            self.model_name = model_name
            self.check_connection()
            return True
        except Exception as e:
            logger.error(f"Failed to set model {model_name}: {e}")
            return False

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        format: Optional[Dict] = None,
        format_name: Optional[str] = None,
        options: Optional[Dict] = None,
        timeout: Optional[float] = None,
    ) -> Optional[Any]:
        """Generate a response from the LLM."""
        try:
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = self._client.chat(
                model=self.model_name,
                messages=messages,
                format=format,
                options=options,
                timeout=timeout,
            )
            return response
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return None

    def chat(
        self,
        messages: List[Dict[str, str]],
        options: Optional[Dict] = None,
        timeout: Optional[float] = None,
    ) -> Optional[Any]:
        """Chat with the LLM using message history."""
        try:
            response = self._client.chat(
                model=self.model_name,
                messages=messages,
                options=options,
                timeout=timeout,
            )
            return response
        except Exception as e:
            logger.error(f"LLM chat failed: {e}")
            return None

    @property
    def is_connected(self) -> bool:
        """Check if connected to Ollama."""
        return self._initialized

    @property
    def current_model(self) -> str:
        """Get the current model name."""
        return self.model_name