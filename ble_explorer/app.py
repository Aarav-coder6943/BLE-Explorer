"""
Application controller — bridges the asyncio event loop and Tkinter.
"""

from __future__ import annotations

import logging

from .gui.main_window import MainWindow
from .utils.async_helper import AsyncHelper
from .utils.logging_utils import setup_logging

logger = logging.getLogger("ble_explorer.app")


class BLEExplorerApp:
    """Top-level application class.

    Creates the asyncio event loop in a background thread and keeps
    Tkinter responsive in the main thread.
    """

    def run(self) -> None:
        """Start the application (blocking)."""
        setup_logging()
        logger.info("BLE Explorer starting")

        async_helper = AsyncHelper()
        root = MainWindow(async_helper=async_helper)

        try:
            root.mainloop()
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
        finally:
            async_helper.shutdown()
            logger.info("BLE Explorer exited")
