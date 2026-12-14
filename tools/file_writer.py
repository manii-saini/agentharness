#!/usr/bin/env python3
"""File Writer tool for Agent Harness Lab.

Creates a report in a dedicated output folder.
Restricted to the project's output directory for security.
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Output directory relative to the project root
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


class FileWriterError(Exception):
    """Raised when file writer operation fails."""
    pass


def write_report(content: str, filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Write a report to the output directory.

    Args:
        content: The report content to write.
        filename: Optional filename. If not generated automatically.

    Returns:
        Dict with 'success', 'data', or 'error' keys.
    """
    try:
        if not content or not content.strip():
            raise FileWriterError("Content is empty or whitespace only")

        # Sanitize filename
        if filename:
            # Remove path traversal attempts
            safe_filename = os.path.basename(filename)
        else:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            safe_filename = f"report_{timestamp}.txt"

        filepath = os.path.join(OUTPUT_DIR, safe_filename)

        # Security: ensure the resolved path is within OUTPUT_DIR
        resolved_output = os.path.realpath(OUTPUT_DIR)
        resolved_filepath = os.path.realpath(filepath)

        if not resolved_filepath.startswith(resolved_output + os.sep) and resolved_filepath != resolved_output:
            raise FileWriterError(
                f"Security: File path {filepath} escapes the output directory"
            )

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return {
            "success": True,
            "data": {
                "filename": safe_filename,
                "filepath": filepath,
                "file_size": os.path.getsize(filepath),
            },
            "error": None,
        }

    except (IOError, OSError) as e:
        logger.error(f"File writer IO error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Failed to write file: {str(e)}",
        }
    except FileWriterError as e:
        logger.error(f"File writer validation error: {e}")
        return {
            "success": False,
            "data": None,
            "error": str(e),
        }
    except Exception as e:
        logger.error(f"Unexpected file writer error: {e}")
        return {
            "success": False,
            "data": None,
            "error": f"Unexpected error: {str(e)}",
        }


def list_reports() -> Dict[str, Any]:
    """
    List reports in the output directory.

    Returns:
        Dict with report listing.
    """
    try:
        if not os.path.exists(OUTPUT_DIR):
            return {
                "success": True,
                "data": [],
                "error": None,
            }

        files = []
        for fname in os.listdir(OUTPUT_DIR):
            fpath = os.path.join(OUTPUT_DIR, fname)
            if os.path.isfile(fpath):
                files.append({
                    "filename": fname,
                    "filepath": fpath,
                    "file_size": os.path.getsize(fpath),
                    "modified": os.path.getmtime(fpath),
                })

        return {
            "success": True,
            "data": sorted(files, key=lambda x: x["modified"], reverse=True),
            "error": None,
        }
    except Exception as e:
        logger.error(f"Error listing reports: {e}")
        return {
            "success": False,
            "data": [],
            "error": str(e),
        }