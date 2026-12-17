"""
Panel displaying the GATT service hierarchy of a connected device.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from ..models.data_models import BLECharacteristic, BLEDescriptor, BLEService


class ServiceTreePanel(ttk.LabelFrame):
    """Discovered GATT services / characteristics / descriptors.

    Signals:
        on_read(char_uuid): Fired when the user clicks the Read button.
        on_notify(char_uuid, enable): Fired when the user toggles notify.
    """

    ICONS = {
        "service": "\U0001F4E6 ",
        "characteristic": "\U0001F4C4 ",
        "descriptor": "\U0001F4CB ",
    }

    def __init__(
        self,
        parent: tk.Widget,
        on_read: Callable[[str], None] | None = None,
        on_notify: Callable[[str, bool], None] | None = None,
        **kwargs: object,
    ) -> None:
        super().__init__(parent, text="GATT Services", padding=4, **kwargs)

        self._on_read = on_read
        self._on_notify = on_notify
        self._char_map: dict[str, str] = {}  # tree iid -> char_uuid

        # Tree
        columns = ("uuid", "handle", "properties", "value")
        self._tree = ttk.Treeview(
            self,
            columns=columns,
            show="tree headings",
            selectmode="browse",
            height=14,
        )

        self._tree.heading("#0", text="Type")
        self._tree.heading("uuid", text="UUID")
        self._tree.heading("handle", text="Handle")
        self._tree.heading("properties", text="Properties")
        self._tree.heading("value", text="Value")

        self._tree.column("#0", width=120, minwidth=100, stretch=False)
        self._tree.column("uuid", width=240, minwidth=180)
        self._tree.column("handle", width=70, minwidth=50, anchor=tk.CENTER)
        self._tree.column("properties", width=160, minwidth=120)
        self._tree.column("value", width=200, minwidth=100)

        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        hsb = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self._tree.xview)
        self._tree.configure(
            yscrollcommand=vsb.set, xscrollcommand=hsb.set
        )

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Button bar
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=(4, 0))

        self._read_btn = ttk.Button(
            btn_frame, text="Read", command=self._on_read_click
        )
        self._read_btn.pack(side=tk.LEFT, padx=2)

        self._notify_btn = ttk.Button(
            btn_frame, text="Enable Notify", command=self._on_notify_toggle
        )
        self._notify_btn.pack(side=tk.LEFT, padx=2)

        self._expand_btn = ttk.Button(
            btn_frame, text="Expand All", command=self.expand_all
        )
        self._expand_btn.pack(side=tk.LEFT, padx=2)

        self._collapse_btn = ttk.Button(
            btn_frame, text="Collapse All", command=self._collapse_all
        )
        self._collapse_btn.pack(side=tk.LEFT, padx=2)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load_services(self, services: list[BLEService]) -> None:
        """Populate the tree with the given service hierarchy."""
        self._clear_tree()
        self._char_map.clear()

        for svc in services:
            svc_iid = self._tree.insert(
                "", tk.END,
                text=f"{self.ICONS['service']}Service",
                values=(svc.uuid, "", "", ""),
                open=True,
            )

            for char in svc.characteristics:
                props_str = " | ".join(char.properties) if char.properties else ""
                char_iid = self._tree.insert(
                    svc_iid, tk.END,
                    text=f"{self.ICONS['characteristic']}Characteristic",
                    values=(char.uuid, f"0x{char.handle:04X}", props_str, ""),
                    open=True,
                )
                self._char_map[char_iid] = char.uuid

                for desc in char.descriptors:
                    self._tree.insert(
                        char_iid, tk.END,
                        text=f"{self.ICONS['descriptor']}Descriptor",
                        values=(desc.uuid, f"0x{desc.handle:04X}", "", ""),
                    )

    def update_value(self, char_uuid: str, value: str) -> None:
        """Update the value column for a characteristic by UUID."""
        for iid, uid in self._char_map.items():
            if uid == char_uuid:
                current = list(self._tree.item(iid, "values"))
                if len(current) >= 4:
                    current[3] = value
                    self._tree.item(iid, values=tuple(current))
                break

    def selected_characteristic(self) -> str | None:
        """Return the UUID of the selected characteristic, or ``None``."""
        sel = self._tree.selection()
        if not sel:
            return None
        # Walk up to find a characteristic parent
        iid = sel[0]
        while iid:
            uid = self._char_map.get(iid)
            if uid:
                return uid
            iid = self._tree.parent(iid)
        return None

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _clear_tree(self) -> None:
        for child in self._tree.get_children():
            self._tree.delete(child)

    def expand_all(self) -> None:
        """Expand every node in the tree."""
        self._expand_recursive("")

    def _expand_recursive(self, iid: str) -> None:
        self._tree.item(iid, open=True)
        for child in self._tree.get_children(iid):
            self._expand_recursive(child)

    def _collapse_all(self) -> None:
        for child in self._tree.get_children():
            self._collapse_recursive(child)

    def _collapse_recursive(self, iid: str) -> None:
        self._tree.item(iid, open=False)
        for child in self._tree.get_children(iid):
            self._collapse_recursive(child)

    def _on_read_click(self) -> None:
        uid = self.selected_characteristic()
        if uid and self._on_read:
            self._on_read(uid)

    def _on_notify_toggle(self) -> None:
        uid = self.selected_characteristic()
        if not uid or not self._on_notify:
            return
        text = self._notify_btn.cget("text")
        enable = text.startswith("Enable")
        self._on_notify(uid, enable)
        self._notify_btn.configure(
            text="Disable Notify" if enable else "Enable Notify"
        )
