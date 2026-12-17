"""
Panel displaying live notification records with timestamps.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from ..models.data_models import NotificationRecord


class NotificationPanel(ttk.LabelFrame):
    """Displays a live scrollable log of incoming notifications.

    Signals:
        on_export(): Fired when the user clicks Export.
        on_clear(): Fired when the user clicks Clear.
    """

    def __init__(
        self,
        parent: tk.Widget,
        on_export: Callable[[], None] | None = None,
        on_clear: Callable[[], None] | None = None,
        **kwargs: object,
    ) -> None:
        super().__init__(parent, text="Notification Log", padding=4, **kwargs)

        self._on_export = on_export
        self._on_clear = on_clear
        self._auto_scroll = tk.BooleanVar(value=True)

        columns = ("time", "uuid", "hex", "decoded")
        self._tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            selectmode="extended",
            height=12,
        )

        self._tree.heading("time", text="Time")
        self._tree.heading("uuid", text="Characteristic UUID")
        self._tree.heading("hex", text="Hex Data")
        self._tree.heading("decoded", text="Decoded")

        self._tree.column("time", width=80, minwidth=70, anchor=tk.CENTER)
        self._tree.column("uuid", width=240, minwidth=180)
        self._tree.column("hex", width=180, minwidth=120)
        self._tree.column("decoded", width=200, minwidth=100)

        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._tree.yview)
        hsb = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self._tree.xview)
        self._tree.configure(
            yscrollcommand=vsb.set, xscrollcommand=hsb.set,
        )

        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Controls
        ctrl = ttk.Frame(self)
        ctrl.grid(row=2, column=0, columnspan=2, pady=(4, 0))

        self._export_btn = ttk.Button(
            ctrl, text="Export Log", command=self._on_export_click
        )
        self._export_btn.pack(side=tk.LEFT, padx=2)

        self._clear_btn = ttk.Button(
            ctrl, text="Clear", command=self._on_clear_click
        )
        self._clear_btn.pack(side=tk.LEFT, padx=2)

        ttk.Checkbutton(
            ctrl, text="Auto-scroll", variable=self._auto_scroll
        ).pack(side=tk.LEFT, padx=8)

        self._count_label = ttk.Label(ctrl, text="Records: 0")
        self._count_label.pack(side=tk.RIGHT, padx=4)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_record(self, record: NotificationRecord) -> None:
        """Append a single notification record to the log."""
        decoded = record.decoded_value or ""
        self._tree.insert(
            "", tk.END,
            values=(
                record.timestamp,
                record.characteristic_uuid,
                record.data_hex,
                decoded,
            ),
        )

        if self._auto_scroll.get():
            last = self._tree.get_children()[-1]
            self._tree.see(last)

        count = len(self._tree.get_children())
        self._count_label.configure(text=f"Records: {count}")

    def add_records(self, records: list[NotificationRecord]) -> None:
        """Bulk-insert a list of records."""
        for rec in records:
            decoded = rec.decoded_value or ""
            self._tree.insert(
                "", tk.END,
                values=(rec.timestamp, rec.characteristic_uuid, rec.data_hex, decoded),
            )
        count = len(self._tree.get_children())
        self._count_label.configure(text=f"Records: {count}")
        last = self._tree.get_children()[-1]
        self._tree.see(last)

    def clear(self) -> None:
        """Remove all entries from the log."""
        for child in self._tree.get_children():
            self._tree.delete(child)
        self._count_label.configure(text="Records: 0")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _on_export_click(self) -> None:
        if self._on_export:
            self._on_export()

    def _on_clear_click(self) -> None:
        if self._on_clear:
            self._on_clear()
