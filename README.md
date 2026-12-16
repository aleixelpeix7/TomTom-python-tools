# TomTom ONE Python Tools

A set of simple, zero-dependency Python scripts to manage old **TomTom ONE (3rd Edition)** and other **GL1** GPS devices on **Windows** and **Linux**. 

I made these because official tools like TomTom HOME are deprecated, and third-party Windows `.exe` tools often get blocked by antivirus software or require admin rights. Everything here uses standard Python libraries and works out of the box.

## What's Included

* **`update_tomtom.py`** – Downloads the latest QuickGPSfix satellite data (`Ephemeris.cab`) directly from TomTom's servers and extracts it to your device so it gets a GPS lock in seconds instead of 15 minutes.
* **`map_manager.py`** – Swaps pre-activated map folders between your PC (`maps/`) and your TomTom's limited storage, automatically keeping your Favorites and recent destinations (`MapSettings.cfg`).
* **`backup_tomtom.py`** – Creates a full backup of your device inside `backups/` and automatically deletes older ones, keeping only the latest 2.
* **`device_info.py`** – Shows your device details, free storage, installed maps, and when your current QuickGPSfix file expires.
* **`gpx_to_itn.py`** – Converts `.gpx` routes into TomTom `.itn` itineraries (automatically trimming large tracks down to the 48-waypoint limit) and copies them to your device.

## Requirements

* **Python 3** (no `pip` packages needed).
* **Windows:** Works natively using built-in `expand.exe`.
* **Linux:** Needs `cabextract` to unpack the satellite data file:
  ```bash
  sudo apt install cabextract   # Debian/Ubuntu/Mint
  sudo pacman -S cabextract     # Arch
  ```

## How to Use

1. Connect your TomTom via USB and tap **Yes** on the screen when prompted.
2. Run whichever script you need from your terminal:

```bash
python backup_tomtom.py
python update_tomtom.py
python map_manager.py
python device_info.py
python gpx_to_itn.py
```

The scripts will automatically find your TomTom drive and create the local folders they need (`backups/`, `maps/`, `gpx/`, `itn_output/`). If you are on Linux and mounted your device in a custom path, you can pass it directly:

```bash
python update_tomtom.py /path/to/tomtom
```

*Note: Always safely eject the USB drive before unplugging the cable.*
