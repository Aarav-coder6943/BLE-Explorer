"""
Main application window — assembles all panels and wires up interactions.
"""

from __future__ import annotations

import logging
import tkinter as tk
from concurrent.futures import Future
from tkinter import ttk, messagebox
from typing import Any

from ..ble.connection import BLEConnection
from ..ble.notifications import NotificationManager
from ..ble.scanner import BLEScanner
from ..models.data_models import BLEDeviceInfo, to_serializable
from ..utils.async_helper import AsyncHelper
from ..utils.file_utils import save_json
from .device_list_panel import DeviceListPanel
from .notification_panel import NotificationPanel
from .service_tree_panel import ServiceTreePanel
from .write_panel import WritePanel

logger = logging.getLogger("ble_explorer.gui")


class MainWindow(tk.Tk):
    """Top-level Tkinter window for the BLE Explorer.

    Uses :class:`AsyncHelper` to run BLE operations on a background
    asyncio event loop.  Futures are polled via ``after()`` so the GUI
    remains responsive.
    """

    MIN_WIDTH = 1100
    MIN_HEIGHT = 700

    def __init__(self, async_helper: AsyncHelper) -> None:
        super().__init__()

        self._async = async_helper
        self._scanner = BLEScanner()
        self._connection: BLEConnection | None = None
        self._notif_mgr = NotificationManager(on_record=self._on_notification)
        self._device_info: list[Any] | None = None

        self._build_ui()
        self._bind_events()

        self.title("BLE Explorer")
        self.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        self.geometry(f"{self.MIN_WIDTH}x{self.MIN_HEIGHT}")
        self.option_add("*tearOff", False)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Poll for async results
        self._pending_futures: list[Future[Any]] = []
        self._poll_futures()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Create and arrange all panels."""
        menubar = tk.Menu(self)
        self.configure(menu=menubar)

        file_menu = tk.Menu(menubar)
        file_menu.add_command(
            label="Export Services\u2026", command=self._on_export_services,
            accelerator="Ctrl+S",
        )
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_close)
        menubar.add_cascade(label="File", menu=file_menu)

        device_menu = tk.Menu(menubar)
        device_menu.add_command(
            label="Scan", command=self._on_start_scan, accelerator="Ctrl+R",
        )
        device_menu.add_command(
            label="Stop Scan", command=self._on_stop_scan,
        )
        device_menu.add_separator()
        device_menu.add_command(
            label="Disconnect", command=self._on_disconnect,
            accelerator="Ctrl+D",
        )
        menubar.add_cascade(label="Device", menu=device_menu)

        self.bind_all("<Control-r>", lambda _: self._on_start_scan())
        self.bind_all("<Control-R>", lambda _: self._on_start_scan())
        self.bind_all("<Control-s>", lambda _: self._on_export_services())
        self.bind_all("<Control-S>", lambda _: self._on_export_services())
        self.bind_all("<Control-d>", lambda _: self._on_disconnect())
        self.bind_all("<Control-D>", lambda _: self._on_disconnect())

        # Toolbar
        toolbar = ttk.Frame(self, padding=4)
        toolbar.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 0))

        self._scan_btn = ttk.Button(
            toolbar, text="Start Scan", command=self._on_start_scan,
        )
        self._scan_btn.pack(side=tk.LEFT, padx=2)

        self._status_label = ttk.Label(toolbar, text="Ready")
        self._status_label.pack(side=tk.RIGHT, padx=8)

        # Paned window
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        left_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)

        self._device_panel = DeviceListPanel(
            left_frame, on_connect=self._on_connect,
        )
        self._device_panel.pack(fill=tk.BOTH, expand=True)

        self._write_panel = WritePanel(left_frame)
        self._write_panel.pack(fill=tk.X, pady=(4, 0))

        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=2)

        self._service_panel = ServiceTreePanel(
            right_frame,
            on_read=self._on_read_char,
            on_notify=self._on_toggle_notify,
        )
        self._service_panel.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

        self._notif_panel = NotificationPanel(
            right_frame,
            on_export=self._on_export_notifications,
            on_clear=self._on_clear_notifications,
        )
        self._notif_panel.pack(fill=tk.BOTH, expand=True)

    def _bind_events(self) -> None:
        """Bind window-level events."""
        self.bind("<Enter>", lambda _: None)

    # ------------------------------------------------------------------
    # Async helpers
    # ------------------------------------------------------------------

    def _run_async(self, coro: Any) -> Future[Any]:
        """Schedule *coro* on the background event loop and track it.

        Returns:
            A :class:`~concurrent.futures.Future` that can be polled.
        """
        future = self._async.run_coro(coro)
        self._pending_futures.append(future)
        return future

    def _poll_futures(self) -> None:
        """Periodically check completed futures for exceptions."""
        still_pending: list[Future[Any]] = []
        for future in self._pending_futures:
            if future.done():
                try:
                    future.result()
                except Exception:
                    logger.exception("Async operation failed")
                    self._status_label.configure(text="Error \u2014 see log")
            else:
                still_pending.append(future)
        self._pending_futures = still_pending
        self.after(200, self._poll_futures)

    # ------------------------------------------------------------------
    # Scanning
    # ------------------------------------------------------------------

    def _on_start_scan(self) -> None:
        self._scan_btn.configure(state="disabled", text="Scanning\u2026")
        self._status_label.configure(text="Scanning\u2026")
        logger.info("Starting BLE scan")
        self._run_async(self._scanner.start(self._on_device_discovered))

    def _on_stop_scan(self) -> None:
        self._run_async(self._scanner.stop())
        self._scan_btn.configure(state="normal", text="Start Scan")
        self._status_label.configure(text="Scan stopped")

    def _on_device_discovered(self, device: Any) -> None:
        """Scanner callback — Bleak detection callback runs on the
        background asyncio thread, so schedule the UI update on the
        main thread via ``after``."""
        name = device.name or "?"
        rssi = getattr(device, "rssi", None)
        self.after(
            0,
            lambda: self._device_panel.add_device(
                device.address, name, rssi
            ),
        )

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------

    def _on_connect(self, address: str) -> None:
        self._status_label.configure(text=f"Connecting to {address}\u2026")

        async def _do_connect() -> None:
            device = self._scanner.get_device(address)
            if device is None:
                self.after(
                    0,
                    lambda: messagebox.showerror(
                        "Connection Error",
                        f"Device {address} no longer available",
                    ),
                )
                return

            self._connection = BLEConnection(device)
            try:
                await self._connection.connect()
            except Exception as exc:
                self._connection = None
                self.after(
                    0,
                    lambda e=exc: messagebox.showerror(
                        "Connection Error", str(e)
                    ),
                )
                return

            services = await self._connection.enumerate_services()
            self.after(0, lambda: self._on_services_loaded(services))
            self.after(
                0,
                lambda: self._status_label.configure(
                    text=f"Connected to {address}"
                ),
            )

            if self._scanner.is_running:
                await self._scanner.stop()
            self.after(
                0,
                lambda: self._scan_btn.configure(
                    state="normal", text="Start Scan"
                ),
            )

        self._run_async(_do_connect())

    def _on_disconnect(self) -> None:
        if not self._connection:
            return
        self._status_label.configure(text="Disconnecting\u2026")

        async def _do_disconnect() -> None:
            await self._connection.disconnect()
            self._connection = None
            self.after(
                0,
                lambda: self._status_label.configure(text="Disconnected"),
            )

        self._run_async(_do_disconnect())

    def _on_services_loaded(self, services: list[Any]) -> None:
        """Populate the service tree from enumerated data."""
        self._service_panel.load_services(services)
        self._service_panel.expand_all()
        self._device_info = services

    # ------------------------------------------------------------------
    # Read characteristic
    # ------------------------------------------------------------------

    def _on_read_char(self, char_uuid: str) -> None:
        if not self._connection or not self._connection.is_connected:
            messagebox.showwarning("Not connected", "Connect to a device first.")
            return

        async def _do_read() -> None:
            try:
                data = await self._connection.read_characteristic(char_uuid)
                hex_str = data.hex()
                self.after(
                    0,
                    lambda: self._service_panel.update_value(
                        char_uuid, hex_str
                    ),
                )
                logger.info("Read %s => %s", char_uuid, hex_str)
            except Exception as exc:
                self.after(
                    0,
                    lambda e=exc: messagebox.showerror(
                        "Read Error", str(e)
                    ),
                )

        self._run_async(_do_read())

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------

    def _on_toggle_notify(self, char_uuid: str, enable: bool) -> None:
        if not self._connection or not self._connection.is_connected:
            messagebox.showwarning("Not connected", "Connect to a device first.")
            return

        async def _do_notify() -> None:
            try:
                if enable:
                    await self._connection.enable_notifications(
                        char_uuid, self._notif_mgr.handle_notification,
                    )
                else:
                    await self._connection.disable_notifications(char_uuid)
            except Exception as exc:
                self.after(
                    0,
                    lambda e=exc: messagebox.showerror(
                        "Notify Error", str(e)
                    ),
                )

        self._run_async(_do_notify())

    def _on_notification(self, record: Any) -> None:
        """Called by NotificationManager on each incoming notification.

        The notification callback may originate from the background
        asyncio thread — schedule UI update on the main thread.
        """
        self.after(0, lambda: self._notif_panel.add_record(record))

    # ------------------------------------------------------------------
    # Export / Clear
    # ------------------------------------------------------------------

    def _on_export_services(self) -> None:
        if self._device_info is None:
            messagebox.showinfo("No Data", "No services to export.")
            return

        info = BLEDeviceInfo(
            address=self._connection.device_address
            if self._connection
            else "?",
            name=self._connection.device_name
            if self._connection
            else "?",
            services=self._device_info,
        )
        path = save_json(to_serializable(info), prefix="ble_services")
        messagebox.showinfo("Exported", f"Services saved to:\n{path}")

    def _on_export_notifications(self) -> None:
        records = self._notif_mgr.get_records()
        if not records:
            messagebox.showinfo("No Data", "No notification records to export.")
            return
        path = save_json(
            [to_serializable(r) for r in records],
            prefix="ble_notifications",
        )
        messagebox.showinfo("Exported", f"Notifications saved to:\n{path}")

    def _on_clear_notifications(self) -> None:
        self._notif_mgr.clear()
        self._notif_panel.clear()

    # ------------------------------------------------------------------
    # Shutdown
    # ------------------------------------------------------------------

    def _on_close(self) -> None:
        logger.info("Shutting down BLE Explorer")

        async def _shutdown() -> None:
            if self._scanner.is_running:
                await self._scanner.stop()
            if self._connection:
                await self._connection.disconnect()

        self._run_async(_shutdown())
        self.destroy()
