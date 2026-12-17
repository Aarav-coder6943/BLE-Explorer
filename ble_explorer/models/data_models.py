"""
Data models for BLE entities using dataclasses.

Provides structured representation of BLE devices, services,
characteristics, and descriptors discovered during scanning.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class BLEDescriptor:
    """Represents a GATT descriptor."""

    uuid: str
    handle: int
    value: bytes | None = None


@dataclass
class BLECharacteristic:
    """Represents a GATT characteristic with its descriptors."""

    uuid: str
    handle: int
    properties: list[str]
    descriptors: list[BLEDescriptor] = field(default_factory=list)


@dataclass
class BLEService:
    """Represents a GATT service containing characteristics."""

    uuid: str
    handle: int | None = None
    characteristics: list[BLECharacteristic] = field(default_factory=list)


@dataclass
class BLEDeviceInfo:
    """High-level representation of a discovered BLE device."""

    address: str
    name: str
    rssi: int | None = None
    services: list[BLEService] = field(default_factory=list)


@dataclass
class NotificationRecord:
    """A single notification event with timestamp and data."""

    timestamp: str
    characteristic_uuid: str
    data_hex: str
    data_raw: list[int]
    decoded_value: str | None = None


def to_serializable(obj: Any) -> Any:
    """Recursively convert dataclass tree to JSON-serializable dicts."""
    if isinstance(obj, (BLEDeviceInfo, BLEService, BLECharacteristic, BLEDescriptor, NotificationRecord)):
        return {k: to_serializable(v) for k, v in obj.__dict__.items()}
    if isinstance(obj, list):
        return [to_serializable(i) for i in obj]
    if isinstance(obj, bytes):
        return list(obj)
    if isinstance(obj, uuid.UUID):
        return str(obj)
    return obj
