"""Double-click to launch BLE Explorer without a console window."""

import sys
import os
from pathlib import Path

# Ensure the project root is on sys.path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0, os.getcwd())

from ble_explorer.app import BLEExplorerApp

BLEExplorerApp().run()
