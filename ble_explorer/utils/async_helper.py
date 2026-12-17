"""
Utility to bridge asyncio coroutines into a Tkinter application.

Runs the asyncio event loop in a daemon background thread and exposes
:meth:`run_coro` which returns a :class:`concurrent.futures.Future`
that can be polled from the main thread.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from concurrent.futures import Future
from typing import Any, Coroutine

logger = logging.getLogger("ble_explorer.async_helper")


class AsyncHelper:
    """Manages an asyncio event loop in a background thread.

    Usage::

        helper = AsyncHelper()
        future = helper.run_coro(some_coro())
        # poll future.done() / future.result() from the main thread
        ...
        helper.shutdown()
    """

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run_loop, daemon=True, name="asyncio-loop"
        )
        self._thread.start()
        logger.debug("AsyncHelper event loop started in background thread")

    def _run_loop(self) -> None:
        """Target for the background thread — runs the loop forever."""
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_forever()
        except Exception:
            logger.exception("AsyncHelper event loop crashed")
        finally:
            self._loop.close()
            logger.debug("AsyncHelper event loop closed")

    def run_coro(self, coro: Coroutine[Any, Any, Any]) -> Future[Any]:
        """Schedule *coro* on the background event loop.

        Returns:
            A :class:`concurrent.futures.Future` that resolves with the
            coroutine's return value.
        """
        return asyncio.run_coroutine_threadsafe(coro, self._loop)

    def shutdown(self, timeout: float = 3.0) -> None:
        """Stop the event loop and join the background thread."""
        if not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=timeout)
        logger.debug("AsyncHelper shut down")
