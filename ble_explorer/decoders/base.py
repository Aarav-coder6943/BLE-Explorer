"""
Base decoder interface for protocol-specific BLE data decoders.

Subclass :class:`BaseDecoder` to register a decoder for a specific
characteristic UUID.  Register it with
:meth:`DecoderRegistry.register` so the UI can display decoded values.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseDecoder(ABC):
    """Abstract decoder for a single characteristic's notification data."""

    @property
    @abstractmethod
    def characteristic_uuid(self) -> str:
        """Return the UUID this decoder handles (canonical lower-case)."""

    @abstractmethod
    def decode(self, data: bytes) -> str:
        """Decode *data* to a human-readable string.

        Args:
            data: Raw notification payload.

        Returns:
            Decoded string representation.
        """


class DecoderRegistry:
    """Global registry mapping characteristic UUIDs to decoder instances."""

    _decoders: dict[str, BaseDecoder] = {}

    @classmethod
    def register(cls, decoder: BaseDecoder) -> None:
        """Register a decoder instance."""
        uid = decoder.characteristic_uuid.lower()
        cls._decoders[uid] = decoder

    @classmethod
    def get(cls, characteristic_uuid: str) -> BaseDecoder | None:
        """Return the registered decoder for *characteristic_uuid*, or ``None``."""
        return cls._decoders.get(characteristic_uuid.lower())

    @classmethod
    def decode(cls, characteristic_uuid: str, data: bytes) -> str | None:
        """Try to decode *data*; return ``None`` if no decoder is registered."""
        decoder = cls.get(characteristic_uuid)
        if decoder is None:
            return None
        try:
            return decoder.decode(data)
        except Exception:
            return f"<decode error>"
