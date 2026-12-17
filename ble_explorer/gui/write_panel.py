"""
Disabled Write panel for future experimental use.

Displayed in the UI but all controls are disabled.  Developers can
enable the panel by toggling the ``disabled`` argument in the
constructor (or by enabling via a future settings toggle).
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class WritePanel(ttk.LabelFrame):
    """Write panel — currently disabled for safety.

    This panel is rendered in the UI so developers can see the layout,
    but all interactive widgets are disabled to prevent accidental
    writes to connected devices.

    To enable, remove the ``disabled`` flag and wire up the
    ``on_write`` callback.
    """

    def __init__(
        self,
        parent: tk.Widget,
        disabled: bool = True,
        **kwargs: object,
    ) -> None:
        super().__init__(parent, text="Write (Disabled)", padding=4, **kwargs)

        row = 0
        ttk.Label(self, text="Characteristic UUID:").grid(
            row=row, column=0, sticky="w", padx=2, pady=2
        )
        self._uuid_var = tk.StringVar()
        self._uuid_entry = ttk.Entry(
            self, textvariable=self._uuid_var, width=44
        )
        self._uuid_entry.grid(row=row, column=1, sticky="ew", padx=2, pady=2)
        row += 1

        ttk.Label(self, text="Hex data to write:").grid(
            row=row, column=0, sticky="w", padx=2, pady=2
        )
        self._data_var = tk.StringVar()
        self._data_entry = ttk.Entry(
            self, textvariable=self._data_var, width=44
        )
        self._data_entry.grid(row=row, column=1, sticky="ew", padx=2, pady=2)
        row += 1

        self._write_type = tk.StringVar(value="with_response")
        ttk.Radiobutton(
            self, text="With response", variable=self._write_type,
            value="with_response",
        ).grid(row=row, column=0, sticky="w", padx=4)
        ttk.Radiobutton(
            self, text="Without response", variable=self._write_type,
            value="without_response",
        ).grid(row=row, column=1, sticky="w", padx=4)
        row += 1

        self._write_btn = ttk.Button(self, text="Write", state="disabled")
        self._write_btn.grid(row=row, column=0, columnspan=2, pady=(4, 0))

        self.columnconfigure(1, weight=1)

        if disabled:
            self._set_disabled()

    def _set_disabled(self) -> None:
        """Disable all interactive widgets in the panel."""
        for child in self.winfo_children():
            if isinstance(child, (ttk.Entry, ttk.Button, ttk.Radiobutton, ttk.Checkbutton)):
                child.configure(state="disabled")
