"""
BLE device scanner using Bleak.

Manages the scanning lifecycle and emits discovered devices via a
callback so the GUI can remain decoupled from the async logic.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from bleak import BleakScanner
from bleak.backends.device import BLEDevice

logger = logging.getLogger("ble_explorer.scanner")


class BLEScanner:
    """Asynchronous BLE scanner that reports discovered devices.

    Maintains a dictionary of discovered devices keyed by MAC address
    so the GUI can look up a device by address when connecting.

    Usage::

        scanner = BLEScanner()
        await scanner.start(callback)
        ...
        await scanner.stop()
    """

    def __init__(self) -> None:
        self._scanner: BleakScanner | None = None
        self._running = False
        self._callback: Callable[[BLEDevice], None] | None = None
        self._devices: dict[str, BLEDevice] = {}

    async def start(
        self, callback: Callable[[BLEDevice], None]
    ) -> None:
        """Begin scanning for BLE devices.

        Args:
            callback: Invoked for every device discovered during
                the scan.  Receives a :class:`BLEDevice` instance.
        """
        if self._running:
            logger.warning("Scanner is already running")
            return

        self._devices.clear()
        self._callback = callback

        async def _detection_callback(
            device: BLEDevice, _: Any
        ) -> None:
            self._devices[device.address] = device
            if self._callback:
                try:
                    self._callback(device)
                except Exception:
                    logger.exception("Error in scanner detection callback")

        self._scanner = BleakScanner(
            detection_callback=_detection_callback,
            scanning_mode="active",
        )

        try:
            await self._scanner.start()
            self._running = True
            logger.info("BLE scanning started (active mode)")
        except Exception:
            logger.exception("Failed to start BLE scanner")
            self._scanner = None
            raise

    async def stop(self) -> None:
        """Stop scanning."""
        if self._scanner and self._running:
            try:
                await self._scanner.stop()
            except Exception:
                logger.exception("Error stopping scanner")
            self._running = False
            self._scanner = None
            logger.info("BLE scanning stopped")

    @property
    def is_running(self) -> bool:
        """``True`` while the scanner is active."""
        return self._running

    def get_device(self, address: str) -> BLEDevice | None:
        """Return the :class:`BLEDevice` for *address*, or ``None``."""
        return self._devices.get(address)
