"""
Logging configuration for the BLE Explorer application.

Sets up both file and console handlers with a consistent format.
"""

import logging
import sys
from pathlib import Path


def setup_logging(log_file: str | None = None) -> logging.Logger:
    """Configure the root logger with file and stream handlers.

    Args:
        log_file: Optional path to a log file.  If ``None`` a default
            path inside ``%TEMP%`` is used.

    Returns:
        The root logger instance.
    """
    if log_file is None:
        temp = Path.home() / "AppData" / "Local" / "Temp"
        temp.mkdir(parents=True, exist_ok=True)
        log_file = str(temp / "ble_explorer.log")

    logger = logging.getLogger("ble_explorer")
    logger.setLevel(logging.DEBUG)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(logging.INFO)
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    logger.info("Logging initialised — file: %s", log_file)
    return logger
