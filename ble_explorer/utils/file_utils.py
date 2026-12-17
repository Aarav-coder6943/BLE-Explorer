"""
File I/O helpers for saving scan results and notification logs as JSON.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger("ble_explorer.file_utils")


def _default_serializer(obj: Any) -> Any:
    """Fallback JSON serializer for non-standard types."""
    if isinstance(obj, bytes):
        return list(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def save_json(
    data: Any,
    directory: str | Path = ".",
    prefix: str = "ble_export",
) -> Path:
    """Serialize *data* to a timestamped JSON file.

    Args:
        data: JSON-serialisable object (or tree of dataclass-derived dicts).
        directory: Target directory.
        prefix: File name prefix before the timestamp.

    Returns:
        Path to the created file.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = directory / f"{prefix}_{ts}.json"

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, default=_default_serializer)

    logger.info("Saved JSON export to %s", path)
    return path
