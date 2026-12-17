"""
Entry point for the BLE Explorer application.

Usage::

    python -m ble_explorer.main
"""

from __future__ import annotations

from .app import BLEExplorerApp


def main() -> None:
    """Launch the BLE Explorer GUI."""
    app = BLEExplorerApp()
    app.run()


if __name__ == "__main__":
    main()
