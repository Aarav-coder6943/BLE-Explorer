"""
BLE connection, service enumeration, and I/O operations.

Wraps a BleakClient and provides a high-level interface for
connecting, disconnecting, reading characteristics, and managing
notification subscriptions.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Callable

from bleak import BleakClient
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.device import BLEDevice
from bleak.backends.service import BleakGATTService

from ..models.data_models import (
    BLECharacteristic,
    BLEDescriptor,
    BLEService,
)

logger = logging.getLogger("ble_explorer.connection")


class BLEConnection:
    """Manages a single BLE device connection.

    Provides methods for connecting, disconnecting, enumerating GATT
    services, reading, and subscribing to notifications.

    Usage::

        conn = BLEConnection(device)
        await conn.connect()
        services = await conn.enumerate_services()
        value = await conn.read_char("0000xxxx-...")
        await conn.enable_notifications("0000xxxx-...", callback)
        ...
        await conn.disconnect()

    Automatic reconnection is attempted for up to *reconnect_attempts*
    times with a *reconnect_delay* second pause between attempts.
    """

    def __init__(
        self,
        device: BLEDevice,
        reconnect_attempts: int = 3,
        reconnect_delay: float = 1.0,
    ) -> None:
        self._device = device
        self._client: BleakClient | None = None
        self._reconnect_attempts = reconnect_attempts
        self._reconnect_delay = reconnect_delay
        self._notification_tasks: dict[str, asyncio.Task[None]] = {}

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    async def connect(self) -> None:
        """Establish a connection to the BLE device.

        Raises:
            asyncio.TimeoutError: If the connection times out.
            Exception: On other connection failures.
        """
        if self._client and self._client.is_connected:
            logger.info("Already connected to %s", self._device.address)
            return

        self._client = BleakClient(
            self._device,
            disconnected_callback=self._on_disconnected,
        )

        last_exc: Exception | None = None
        for attempt in range(1, self._reconnect_attempts + 1):
            try:
                logger.info(
                    "Connecting to %s (%s) – attempt %d/%d",
                    self._device.name or "?",
                    self._device.address,
                    attempt,
                    self._reconnect_attempts,
                )
                await self._client.connect(timeout=15.0)
                logger.info(
                    "Connected to %s (%s)",
                    self._device.name or "?",
                    self._device.address,
                )
                return
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "Connection attempt %d failed: %s", attempt, exc
                )
                if attempt < self._reconnect_attempts:
                    await asyncio.sleep(self._reconnect_delay)

        raise ConnectionError(
            f"Could not connect to {self._device.address} after "
            f"{self._reconnect_attempts} attempts"
        ) from last_exc

    async def disconnect(self) -> None:
        """Disconnect from the device."""
        self._cancel_all_notifications()
        if self._client and self._client.is_connected:
            try:
                await self._client.disconnect()
                logger.info("Disconnected from %s", self._device.address)
            except Exception:
                logger.exception("Error during disconnect")
        self._client = None

    async def reconnect(self) -> None:
        """Attempt to reconnect using stored device info."""
        await self.disconnect()
        await self.connect()

    @property
    def is_connected(self) -> bool:
        """``True`` if the client reports an active connection."""
        return self._client is not None and self._client.is_connected

    @property
    def device_address(self) -> str:
        """Bluetooth MAC address of the connected device."""
        return self._device.address

    @property
    def device_name(self) -> str:
        """Advertised name of the connected device."""
        return self._device.name or "Unknown"

    def _on_disconnected(self, client: BleakClient) -> None:
        """Internal callback when the device disconnects unexpectedly."""
        logger.warning("Device %s disconnected unexpectedly", client.address)

    # ------------------------------------------------------------------
    # GATT enumeration
    # ------------------------------------------------------------------

    async def enumerate_services(self) -> list[BLEService]:
        """Discover all services, characteristics, and descriptors.

        Returns:
            A list of :class:`BLEService` instances describing the
            full GATT tree.
        """
        if not self._client or not self._client.is_connected:
            raise RuntimeError("Not connected")

        # In Bleak 3.x the service collection is populated during
        # connection and accessible via the ``services`` property.
        collection = self._client.services
        resolved: list[BLEService] = []

        for svc in collection:
            model = BLEService(
                uuid=str(svc.uuid),
                handle=svc.handle,
            )

            for char in svc.characteristics:
                char_model = BLECharacteristic(
                    uuid=str(char.uuid),
                    handle=char.handle,
                    properties=list(char.properties),
                )

                for desc in char.descriptors:
                    char_model.descriptors.append(
                        BLEDescriptor(
                            uuid=str(desc.uuid),
                            handle=desc.handle,
                        )
                    )

                model.characteristics.append(char_model)

            resolved.append(model)

        logger.info(
            "Enumerated %d services for %s",
            len(resolved),
            self._device.address,
        )
        return resolved

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def read_characteristic(self, char_uuid: str) -> bytearray:
        """Read the current value of a characteristic.

        Args:
            char_uuid: The characteristic UUID to read.

        Returns:
            Raw bytearray value.

        Raises:
            RuntimeError: If not connected.
            Exception: On read failure.
        """
        if not self._client or not self._client.is_connected:
            raise RuntimeError("Not connected")
        try:
            value = await self._client.read_gatt_char(char_uuid)
            logger.debug("Read %d bytes from %s", len(value), char_uuid)
            return value
        except Exception:
            logger.exception("Failed to read characteristic %s", char_uuid)
            raise

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------

    async def enable_notifications(
        self,
        char_uuid: str,
        callback: Callable[[str, bytearray], None],
    ) -> None:
        """Subscribe to notifications/indications on a characteristic.

        Args:
            char_uuid: Characteristic UUID to subscribe to.
            callback: Called with ``(uuid, data)`` for each notification.
        """
        if not self._client or not self._client.is_connected:
            raise RuntimeError("Not connected")

        async def _wrapper(sender: BleakGATTCharacteristic, data: bytearray) -> None:
            try:
                callback(str(sender.uuid), data)
            except Exception:
                logger.exception("Error in notification callback for %s", sender.uuid)

        try:
            await self._client.start_notify(char_uuid, _wrapper)
            logger.info("Notifications enabled on %s", char_uuid)
        except Exception:
            logger.exception("Failed to enable notifications on %s", char_uuid)
            raise

    async def disable_notifications(self, char_uuid: str) -> None:
        """Unsubscribe from notifications on a characteristic."""
        if not self._client or not self._client.is_connected:
            raise RuntimeError("Not connected")
        try:
            await self._client.stop_notify(char_uuid)
            logger.info("Notifications disabled on %s", char_uuid)
        except Exception:
            logger.exception("Failed to disable notifications on %s", char_uuid)
            raise

    def _cancel_all_notifications(self) -> None:
        """Cancel any running notification forwarding tasks."""
        for task in self._notification_tasks.values():
            task.cancel()
        self._notification_tasks.clear()
