"""
Panel showing discovered BLE devices during scanning.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable


class DeviceListPanel(ttk.LabelFrame):
    """Discovered BLE devices in a tree-like table.

    Signals:
        on_connect(address): Fired when the user double-clicks or
            presses the Connect button.
    """

    def __init__(
        self,
        parent: tk.Widget,
        on_connect: Callable[[str], None] | None = None,
        **kwargs: object,
    ) -> None:
        super().__init__(parent, text="Discovered Devices", padding=4, **kwargs)

        self._on_connect = on_connect
        self._devices: dict[str, dict[str, str | int | None]] = {}

        # Treeview
        columns = ("name", "address", "rssi")
        self._tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=12,
        )

        self._tree.heading("name", text="Name")
        self._tree.heading("address", text="Address")
        self._tree.heading("rssi", text="RSSI")

        self._tree.column("name", width=160, minwidth=100)
        self._tree.column("address", width=180, minwidth=140)
        self._tree.column("rssi", width=60, minwidth=50, anchor=tk.CENTER)

        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._tree.bind("<Double-1>", self._on_double_click)

        # Connect button
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=1, column=0, columnspan=2, pady=(4, 0))
        self._connect_btn = ttk.Button(
            btn_frame, text="Connect", command=self._on_connect_click
        )
        self._connect_btn.pack(side=tk.LEFT, padx=2)
        self._clear_btn = ttk.Button(
            btn_frame, text="Clear", command=self._clear_devices
        )
        self._clear_btn.pack(side=tk.LEFT, padx=2)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_device(
        self, address: str, name: str, rssi: int | None
    ) -> None:
        """Add or update a device entry in the list.

        If a device with the same *address* already exists and the
        name was previously empty, the name is updated.
        """
        existing = self._devices.get(address)
        if existing is not None:
            if existing.get("name") in (None, "", "?"):
                existing["name"] = name
                existing["rssi"] = rssi
                self._refresh_row(address, name, rssi)
            return

        self._devices[address] = {"name": name, "rssi": rssi}
        display_name = name if name else "?"
        self._tree.insert(
            "", tk.END, iid=address,
            values=(display_name, address, rssi if rssi is not None else ""),
        )

    def selected_address(self) -> str | None:
        """Return the address of the currently selected row, or ``None``."""
        sel = self._tree.selection()
        return sel[0] if sel else None

    def remove_device(self, address: str) -> None:
        """Remove a device from the list."""
        if address in self._devices:
            del self._devices[address]
        if self._tree.exists(address):
            self._tree.delete(address)

    def clear(self) -> None:
        """Remove all device entries."""
        self._devices.clear()
        for item in self._tree.get_children():
            self._tree.delete(item)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _refresh_row(self, address: str, name: str, rssi: int | None) -> None:
        if self._tree.exists(address):
            display_name = name if name else "?"
            self._tree.item(
                address,
                values=(display_name, address, rssi if rssi is not None else ""),
            )

    def _on_double_click(self, _event: tk.Event) -> None:
        self._fire_connect()

    def _on_connect_click(self) -> None:
        self._fire_connect()

    def _fire_connect(self) -> None:
        addr = self.selected_address()
        if addr and self._on_connect:
            self._on_connect(addr)

    def _clear_devices(self) -> None:
        self.clear()
