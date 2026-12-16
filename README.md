# TomTom ONE Python Tools

A set of lightweight, zero-dependency Python 3 scripts to manage legacy **TomTom ONE (3rd Edition)** and other **GL1** GPS devices on **Windows** and **Linux**.

I built these because official tools like TomTom HOME are deprecated, and third-party `.exe` utilities often trigger antivirus warnings or require administrator privileges. Everything here uses standard Python libraries and works out of the box.

## Scripts & How They Work

### 1. `update_tomtom.py` (QuickGPSfix Satellite Updater)
Legacy GL1 devices lose their satellite almanac quickly due to the GPS Week Number Rollover (WNRO), causing slow cold starts (10–15 minutes).
* Reads your device's `DeviceUniqueID` directly from `ttgo.bif`.
* Downloads the latest `Ephemeris.cab` file for the Global Locate (GL1) chip straight from TomTom's servers.
* Clears outdated files in `/ephem` and unpacks the new satellite orbits (`ee_meta.txt`, `lto.dat`) using native `expand.exe` on Windows or `cabextract` on Linux.

### 2. `map_manager.py` (Map Swapper & Extractor)
Because older models like the ONE 3rd Edition have limited internal storage (1–2 GB) and no SD slot, this script lets you rotate pre-activated maps between your PC (`maps/`) and your GPS:
* **Swap a map:** Checks free space beforehand, backs up the current GPS map to your PC if you don't have it yet, removes it from the device, copies the new map over, and transfers your **Favorites & Recent Destinations (`MapSettings.cfg`)** so you don't lose them.
* **Install a map:** Copies a map from your local `maps/` folder to the TomTom if you still have free space, offering to copy your Favorites from an existing map.
* **Extract map(s):** Copies one or all maps from your TomTom to your PC's `maps/` folder, with an option to delete them from the GPS afterward to free up space.

### 3. `backup_tomtom.py` (Rolling Full Backup)
Creates a complete timestamped backup of your TomTom inside `backups/backup_YYYYMMDD_HHMMSS`.
* Copies the entire device while ignoring OS system folders (`System Volume Information`, `$RECYCLE.BIN`, `.Trash`).
* Automatically deletes older backups once finished, keeping only the **latest 2** to save disk space.

### 4. `device_info.py` (Hardware & Status Checker)
Reads your device's internal configuration (`ttgo.bif`), storage metrics, and ephemeris metadata to display a quick summary:
* Model name, Serial Number, `DeviceUniqueID`, Navcore version, Bootloader, and GPS chip firmware.
* Total, used, and free storage in MB.
* Installed maps and the exact **UTC expiration date** of your current QuickGPSfix file (`VALID` or `EXPIRED`).

---

## Requirements

* **Python 3.6+** (Standard library only — no `pip install` needed).
* **Windows:** Works natively using built-in `expand.exe`.
* **Linux:** Requires `cabextract` to unpack `.cab` files for `update_tomtom.py`:
  ```bash
  sudo apt install cabextract   # Debian/Ubuntu/Mint
  sudo pacman -S cabextract     # Arch Linux
  ```

## How to Use

1. Connect your TomTom via USB and tap **Yes** on the device screen when prompted.
2. Run whichever script you need from your terminal:

```bash
python backup_tomtom.py
python device_info.py
python update_tomtom.py
python map_manager.py
```

The scripts automatically detect your TomTom drive and create any local folders they need (`backups/`, `maps/`). If your device is mounted in a custom path on Linux, you can pass it as an argument:

```bash
python update_tomtom.py /path/to/tomtom
```

*Always safely eject the USB drive from your OS before unplugging the cable.*
