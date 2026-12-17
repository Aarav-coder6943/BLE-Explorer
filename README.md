# BLE Explorer

A desktop Bluetooth Low Energy scanner and inspector. Scan for nearby BLE devices, connect, browse their service/characteristic tree, subscribe to notifications and write values to characteristics — a debugging companion for anyone building BLE hardware.


## Screenshots

![BLE Explorer - device scan list](docs/screenshots/ble_explorer.png)

## Features

- Scan for nearby BLE devices with live RSSI
- Connect and enumerate services and characteristics
- Subscribe to characteristic notifications
- Write values to characteristics from the GUI
- Device list, service tree, notification and write panels

## Tech Stack

Python 3.10+, [bleak](https://github.com/hbldh/bleak) (async BLE), tkinter/ttk GUI (standard library — no extra GUI dependency)

## Getting Started

```bash
pip install -r requirements.txt
```

Run it:

```bat
run.bat
```

or double-click `run.pyw` (launches without a console window).

## Project Layout

```
BLE explorer/
├── run.pyw              # Windowed launcher
├── run.bat              # Console launcher
├── requirements.txt
└── ble_explorer/
    ├── main.py          # App bootstrap
    ├── app.py           # Application controller
    ├── config.py        # Settings
    ├── gui/             # tkinter panels (device list, service tree, notifications, write)
    └── ...
```

## Platform Notes

- **Windows:** works with the built-in Bluetooth adapter; a serial-capable BLE dongle is not required.
- BLE access requires Bluetooth to be enabled and the OS to grant permission to the app.

---

**About the author:** I'm Aarav, a 15-year-old developer, and this project is one of my self-taught experiments. Found a bug or have an idea? Open an issue — I'd love to hear it.