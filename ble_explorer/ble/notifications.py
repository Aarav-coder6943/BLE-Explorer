"""
High-level notification manager.

Bridges raw Bleak notification callbacks into the GUI by scheduling
updates on the Tkinter main thread via an ``after`` callback.
"""

from __future__ import annotations

import logging
from collections import deque
from datetime import datetime
from typing import Callable

from ..models.data_models import NotificationRecord
from ..decoders.base import DecoderRegistry

logger = logging.getLogger("ble_explorer.notifications")


class NotificationManager:
    """Collects and stores notification records.

    Each incoming notification is wrapped in a
    :class:`NotificationRecord` and passed to an optional GUI callback.

    Usage::

        mgr = NotificationManager(on_record=lambda rec: ...)
        # pass mgr.handle_notification as the Bleak callback
    """

    def __init__(
        self,
        max_records: int = 10_000,
        on_record: Callable[[NotificationRecord], None] | None = None,
    ) -> None:
        self._records: deque[NotificationRecord] = deque(maxlen=max_records)
        self._on_record = on_record

    def handle_notification(self, char_uuid: str, data: bytearray) -> None:
        """Process an incoming notification.

        Creates a :class:`NotificationRecord` and passes it to the
        registered callback (if any).

        Args:
            char_uuid: The characteristic that sent the notification.
            data: Raw notification payload.
        """
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        decoded = DecoderRegistry.decode(char_uuid, bytes(data))

        record = NotificationRecord(
            timestamp=ts,
            characteristic_uuid=char_uuid,
            data_hex=data.hex(),
            data_raw=list(data),
            decoded_value=decoded,
        )

        self._records.append(record)
        logger.debug("Notification on %s: %s", char_uuid, data.hex())

        if self._on_record:
            try:
                self._on_record(record)
            except Exception:
                logger.exception("Error in notification on_record callback")

    def get_records(self) -> list[NotificationRecord]:
        """Return all stored notification records in order."""
        return list(self._records)

    def clear(self) -> None:
        """Remove all stored records."""
        self._records.clear()
        logger.debug("Notification records cleared")
