# TomTom ONE Python Tools

A set of lightweight, zero-dependency Python 3 tools (available as an all-in-one **Desktop GUI** or individual **CLI tools**) to manage legacy **TomTom ONE (3rd Edition)** and other **GL1** GPS devices on **Windows** and **Linux**.

I built these because official software like TomTom HOME is deprecated, and third-party `.exe` utilities often trigger antivirus warnings or require administrator rights. Everything here uses Python's standard library and works out of the box.

---

## Features & Tools

* **Desktop GUI (`TomTomManager` / `gui.py`)** – Combines all tools below into a single window with real-time progress bars, safe cancellation, and a folder browser for custom mount paths.
* **`update_ephemeris.py`** – Reads your `DeviceUniqueID` from `ttgo.bif`, downloads the latest QuickGPSfix satellite data (`Ephemeris.cab`) from TomTom's servers, and extracts the new orbits into `/ephem` so your GPS locks in seconds instead of 15 minutes.
* **`map_mgr.py`** – Manages pre-activated map folders between your PC (`maps/`) and your TomTom's limited internal storage:
  * **Swap:** Checks free space, backs up your current GPS map to your PC if needed, replaces it with the selected map, and transfers your **Favorites & Recent Destinations (`MapSettings.cfg`)**.
  * **Install:** Copies a map from `maps/` to your TomTom if free space allows, offering to copy your Favorites from an existing map.
  * **Extract:** Copies or moves one or multiple maps from your TomTom to your PC's `maps/` folder.
* **`backup.py`** – Creates a full timestamped backup inside `backups/backup_YYYYMMDD_HHMMSS` (ignoring OS system folders) and automatically deletes older ones, keeping only the **latest 2**.
* **`device_info.py`** – Displays your device model, serial number, `DeviceUniqueID`, Navcore/Bootloader/GPS firmware versions, free storage, installed maps, and the exact **UTC expiration date** of your QuickGPSfix file.

---

## Quick Start

1. Connect your TomTom via USB and tap **Yes** on the device screen when prompted.
2. Choose how you want to run the tools:

### Option A: Standalone Executables (No Python Needed)
Download the **GUI** or **CLI** `.zip` for your OS from the [Releases](../../releases) page and extract it anywhere:

* **Windows:**
  * **GUI:** Double-click `TomTomManager.exe`.
  * **CLI:** Run `device_info.exe`, `update_ephemeris.exe`, `map_mgr.exe`, or `backup.exe`.
  > **SmartScreen Warning:** Because these binaries are built with PyInstaller and are not digitally signed, Windows may show a *"Windows protected your PC"* pop-up. Click **More info** -> **Run anyway**, or run the Python scripts directly.

* **Linux:**
  Grant execution permissions the first time, then run:
  ```bash
  # GUI
  chmod +x TomTomManager && ./TomTomManager

  # CLI
  chmod +x device_info update_ephemeris map_mgr backup
  ./device_info
  ```

### Option B: Run from Python Source
Clone or download the repository (Python 3.6+ required, no `pip install` needed):

```bash
# Launch the Desktop GUI
python gui.py

# Or run individual CLI scripts
python device_info.py
python update_ephemeris.py
python map_mgr.py
python backup.py
```

> **Important:** When running `gui.py` from source, keep all four CLI scripts (`backup.py`, `device_info.py`, `map_mgr.py`, `update_ephemeris.py`) in the **same directory**, as the GUI imports them directly.

---

## Linux System Dependencies

* **`cabextract`** is required on Linux to unpack QuickGPSfix satellite files:
  ```bash
  sudo apt install cabextract   # Debian/Ubuntu/Mint
  sudo pacman -S cabextract     # Arch Linux
  ```
* **`python3-tk`** is only needed if you run `gui.py` from Python source (not needed for the standalone `TomTomManager` binary):
  ```bash
  sudo apt install python3-tk   # Debian/Ubuntu/Mint
  sudo pacman -S tk             # Arch Linux
  ```

---

## Notes
* Both the GUI and CLI tools automatically detect your TomTom drive and create local `backups/` and `maps/` folders next to the executable or script.
* If your device is mounted in a custom path on Linux, click **Browse** in the GUI or pass the path as an argument to any CLI tool (e.g., `./update_ephemeris /path/to/tomtom`).
* *Always safely eject the USB drive from your OS before unplugging the cable.*

